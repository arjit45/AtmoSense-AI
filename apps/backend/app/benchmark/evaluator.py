"""Synthetic Benchmark Accuracy & Latency Evaluator.

Executes the pipeline against labeled synthetic benchmark streams and calculates:
  - Detection Precision, Recall, and F1-Score (Target > 0.90)
  - Extreme Weather Preservation Rate (Target > 0.95)
  - Healing RMSE for corrected FAULT samples (Target < 1.0 °C)
  - Average Processing Latency in ms/obs (Target < 50 ms)
  - Estimated Energy Savings % from adaptive sampling

Saves benchmark evaluation runs into `benchmark/results/` directory as JSON reports.
"""

import json
import math
import os
import random
import time
from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy.ext.asyncio import AsyncSession

from app.benchmark.dataset_generator import generate_synthetic_benchmark_stream
from app.pipeline.energy.energy_metrics import compute_energy_savings
from app.pipeline.orchestrator import process_observation

_RESULTS_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "benchmark", "results"
)


def save_benchmark_report(report: Dict[str, Any]) -> str:
    """Persists a benchmark evaluation report to disk in benchmark/results/."""
    os.makedirs(_RESULTS_DIR, exist_ok=True)
    ts_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join(_RESULTS_DIR, f"benchmark_report_{ts_str}.json")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return filepath


async def evaluate_benchmark_accuracy(
    db: AsyncSession, num_samples: int = 100, save_report: bool = True, seed: int = 42
) -> Dict[str, Any]:
    """Evaluates pipeline accuracy & latency metrics against synthetic benchmark stream.

    The `seed` parameter allows evaluating against a held-out stream (seed not
    used for threshold tuning or ML training) to verify generalisation.
    """
    from sqlalchemy import select

    from app.models.station import Station
    from app.pipeline.ingestion.raw_store import store_raw_observation

    # Seed benchmark stations into DB if missing so spatial QC has neighbours
    st_check = (
        (await db.execute(select(Station).where(Station.station_id == "benchmark-aws-01")))
        .scalars()
        .first()
    )
    if not st_check:
        stations = [
            Station(
                station_id="benchmark-aws-01",
                name="Benchmark AWS 1",
                latitude=37.77,
                longitude=-122.41,
                elevation_m=100.0,
                status="ACTIVE",
            ),
            Station(
                station_id="benchmark-aws-02",
                name="Benchmark AWS 2",
                latitude=37.78,
                longitude=-122.42,
                elevation_m=110.0,
                status="ACTIVE",
            ),
            Station(
                station_id="benchmark-aws-03",
                name="Benchmark AWS 3",
                latitude=37.76,
                longitude=-122.40,
                elevation_m=90.0,
                status="ACTIVE",
            ),
        ]
        db.add_all(stations)
        await db.commit()

        # Seed baseline normal observations for neighbours so spatial corroboration works
        now_ts = datetime.now(timezone.utc)
        for s_id in ("benchmark-aws-02", "benchmark-aws-03"):
            n_obs = {
                "station_id": s_id,
                "timestamp": now_ts,
                "temperature_c": 25.0,
                "pressure_hpa": 1013.25,
                "humidity_rh": 60.0,
                "edge_state": "NORMAL",
            }
            await store_raw_observation(db, n_obs)

    # Warm up the ML classifier BEFORE the timed loop: the sklearn/joblib
    # import chain costs seconds and would otherwise poison P99 latency.
    from app.pipeline.hypothesis.ml_classifier import warm_up

    warm_up()

    stream = generate_synthetic_benchmark_stream(num_samples=num_samples, seed=seed)

    tp = 0  # True Positives: Fault detected correctly
    fp = 0  # False Positives: Normal/Weather flagged as Fault
    fn = 0  # False Negatives: Fault missed
    tn = 0  # True Negatives: Normal correctly preserved

    weather_total = 0
    weather_preserved = 0

    # RMSE tracking for healed FAULT samples
    rmse_sum_sq: float = 0.0
    rmse_count: int = 0

    # Energy savings: count packets that would be heartbeat vs full
    normal_packets = 0
    fault_packets = 0
    total_packets = 0
    ambiguous_corroboration_count = 0

    latencies_ms: List[float] = []

    # Isolated RNG for realistic spatial micro-variance in neighbour observation seeds
    rng_eval = random.Random(42)

    for item in stream:
        gt_label = item["ground_truth_label"]
        gt_temp = item.get("ground_truth_temp")
        total_packets += 1

        raw_ts = item["timestamp"]
        if isinstance(raw_ts, str):
            ts_dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
        else:
            ts_dt = raw_ts

        obs_clean = {
            "station_id": item["station_id"],
            "timestamp": ts_dt,
            "temperature_c": item["temperature_c"],
            "pressure_hpa": item["pressure_hpa"],
            "humidity_rh": item["humidity_rh"],
            "edge_state": item["edge_state"],
        }
        raw_obs = await store_raw_observation(db, obs_clean)

        # Store neighbour trusted observations with realistic spatial micro-jitter
        from app.models.trusted_observation import TrustedObservation

        for s_id in ("benchmark-aws-02", "benchmark-aws-03"):
            n_temp = round(float(item.get("ground_truth_temp", 25.0)) + rng_eval.gauss(0, 0.4), 2)
            n_raw = await store_raw_observation(
                db,
                {
                    "station_id": s_id,
                    "timestamp": ts_dt,
                    "temperature_c": n_temp,
                    "pressure_hpa": item["pressure_hpa"],
                    "humidity_rh": item["humidity_rh"],
                    "edge_state": "NORMAL",
                },
            )
            trusted_row = TrustedObservation(
                raw_obs_id=n_raw.id,
                station_id=s_id,
                timestamp=ts_dt,
                t_trusted=n_temp,
                p_trusted=item["pressure_hpa"],
                rh_trusted=item["humidity_rh"],
                t_source="RAW",
                p_source="RAW",
                rh_source="RAW",
                physics_validated=True,
            )
            db.add(trusted_row)
        await db.commit()

        item_packet = dict(item)
        item_packet["obs_id"] = raw_obs.id

        t_start = time.perf_counter()
        result = await process_observation(item_packet, db)
        t_elapsed_ms = (time.perf_counter() - t_start) * 1000.0
        latencies_ms.append(t_elapsed_ms)

        if getattr(result, "corroboration_ambiguous", False):
            ambiguous_corroboration_count += 1

        predicted_fault = result.state in ("FAULT", "SUSPECT")

        # ── Extreme weather preservation ──────────────────────────────────
        if gt_label == "EXTREME_WEATHER":
            weather_total += 1
            if result.state in ("VALID", "SUSPECT") and not result.physics_evidence.violations:
                weather_preserved += 1

        # ── Fault detection metrics ───────────────────────────────────────
        if gt_label == "FAULT":
            if predicted_fault:
                tp += 1
            else:
                fn += 1
            fault_packets += 1
        elif gt_label == "NORMAL":
            if predicted_fault:
                fp += 1
            else:
                tn += 1
            normal_packets += 1

        # ── Healing RMSE (for healed FAULT observations) ──────────────────
        # Compare the healed trusted temperature against the clean ground truth
        if (
            gt_label == "FAULT"
            and gt_temp is not None
            and result.state in ("FAULT", "SUSPECT")
            and hasattr(result, "physics_evidence")
        ):
            # The trusted temperature comes from the trusted_observation row;
            # here we approximate via the physics/healing path result.
            # If a kriging estimate exists, that was the healed value.
            healed_temp = None
            if result.spatial_evidence.kriging_estimate is not None:
                healed_temp = result.spatial_evidence.kriging_estimate
            if healed_temp is not None and gt_temp is not None:
                err = healed_temp - gt_temp
                rmse_sum_sq += err * err
                rmse_count += 1

        # ── Energy accounting ─────────────────────────────────────────────
        # NORMAL observations are heartbeats (64 bytes); FAULT/WEATHER are full packets
        if gt_label == "NORMAL":
            pass  # heartbeat; baseline already counted above

    # ── Aggregate metrics ─────────────────────────────────────────────────
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1_score = (2 * precision * recall) / max(1e-6, precision + recall)

    # Matthews Correlation Coefficient (MCC)
    mcc_denom = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    mcc = float((tp * tn - fp * fn) / mcc_denom) if mcc_denom > 0 else 0.0

    # False Alarms per 1,000 normal observations
    false_alarms_per_1000 = float((fp / max(1, normal_packets)) * 1000.0)

    preservation_rate = weather_preserved / max(1, weather_total)
    avg_latency_ms = float(sum(latencies_ms) / max(1, len(latencies_ms)))

    # Latency percentiles (P50, P95, P99)
    try:
        from benchmark.latency import compute_percentiles

        lat_pct = compute_percentiles(latencies_ms)
    except Exception:
        import numpy as np

        lat_pct = {
            "p50": float(np.percentile(latencies_ms, 50)) if latencies_ms else 0.0,
            "p95": float(np.percentile(latencies_ms, 95)) if latencies_ms else 0.0,
            "p99": float(np.percentile(latencies_ms, 99)) if latencies_ms else 0.0,
        }

    healing_rmse = math.sqrt(rmse_sum_sq / max(1, rmse_count)) if rmse_count > 0 else None

    # Energy: normal heartbeats save bytes vs full packet (512 bytes)
    from app.config import settings

    baseline_bytes = total_packets * settings.ENERGY_BASELINE_PACKET_BYTES
    full_packets_count = fault_packets + weather_total
    actual_bytes = normal_packets * 64 + full_packets_count * settings.ENERGY_BASELINE_PACKET_BYTES
    energy_savings_pct = compute_energy_savings(actual_bytes, baseline_bytes)

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "num_samples": num_samples,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1_score, 4),
        "mcc": round(mcc, 4),
        "false_alarms_per_1000": round(false_alarms_per_1000, 2),
        "extreme_weather_preservation_rate": round(preservation_rate, 4),
        "avg_latency_ms": round(avg_latency_ms, 2),
        "p50_latency_ms": round(lat_pct["p50"], 2),
        "p95_latency_ms": round(lat_pct["p95"], 2),
        "p99_latency_ms": round(lat_pct["p99"], 2),
        "healing_rmse_celsius": round(healing_rmse, 4) if healing_rmse is not None else None,
        "energy_savings_pct": round(energy_savings_pct, 2),
        "ambiguous_corroboration_count": ambiguous_corroboration_count,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "rmse_healed_samples": rmse_count,
        "targets_met": {
            "f1_score_target_met": f1_score >= 0.90,
            "preservation_rate_target_met": preservation_rate >= 0.95,
            "latency_target_met": avg_latency_ms <= 50.0,
            "p95_latency_target_met": lat_pct["p95"] <= 100.0,
            "healing_rmse_target_met": (healing_rmse is not None and healing_rmse < 1.0),
        },
        "notes": (
            "Targets are evaluated against synthetic labeled streams "
            "including all PRD Section 32 fault classes. "
            "Includes P50/P95/P99 latency percentiles, MCC, and "
            "False Alarms per 1,000 normal packets."
        ),
    }

    if save_report:
        report["saved_filepath"] = save_benchmark_report(report)

    return report
