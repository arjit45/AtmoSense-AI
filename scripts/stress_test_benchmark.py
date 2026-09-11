"""Brutally Honest Benchmark & Stress Test Suite for AtmoSense AI.

Evaluates the pipeline under:
1. Standard synthetic stream at various sample sizes (500, 2000, 5000)
2. Realistic / Messy Real-World Stream (Subtle faults, noisy neighbors, sensor jitter, microclimatic anomalies)
3. Large-Scale Throughput & Latency Test
"""
import asyncio
import math
import os
import random
import sys
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

# Setup environment
_BACKEND_ROOT = os.path.join(os.path.dirname(__file__), "..", "apps", "backend")
sys.path.insert(0, _BACKEND_ROOT)
os.environ["ENV"] = "testing"
os.environ["JWT_SECRET_KEY"] = "stress_test_secret_key_1234567890123456"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.models.raw_observation import Base as AppBase, RawObservation
from app.models.trusted_observation import TrustedObservation
from app.models.station import Station
from app.pipeline.ingestion.raw_store import store_raw_observation
from app.pipeline.orchestrator import process_observation
from app.pipeline.hypothesis.ml_classifier import warm_up


def generate_messy_realworld_stream(
    num_samples: int = 2000,
    seed: int = 123,
    subtle_faults: bool = True,
    sensor_noise_sigma: float = 0.8,
) -> List[Dict[str, Any]]:
    """Generates realistic telemetry with subtle, low-SNR faults and non-ideal sensor physics."""
    rng = random.Random(seed)
    base_time = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    dataset = []

    base_temp = 22.0
    base_pressure = 1013.25
    base_rh = 55.0

    drift_accumulation = 0.0
    step_offset = 0.0

    for i in range(num_samples):
        ts = base_time + timedelta(minutes=i * 5)
        hour = ts.hour

        # Diurnal wave with realistic non-linear harmonics and gustiness
        diurnal_temp = 5.0 * math.sin((hour - 9) * math.pi / 12.0) + 0.5 * math.sin((hour - 3) * math.pi / 6.0)
        diurnal_rh = -12.0 * math.sin((hour - 9) * math.pi / 12.0)

        # Non-Gaussian / heavy-tailed noise (Student-t / Cauchy component for occasional wind drafts)
        draft = rng.gauss(0, sensor_noise_sigma)
        if rng.random() < 0.02:
            draft += rng.choice([-1, 1]) * rng.uniform(1.2, 2.2)  # Solar pocket / shade gust

        temp_c = base_temp + diurnal_temp + draft
        pressure_hpa = base_pressure + rng.gauss(0, 0.7)
        humidity_rh = max(10.0, min(98.0, base_rh + diurnal_rh + rng.gauss(0, 1.5)))

        temp_c += step_offset
        ground_truth_temp = round(temp_c, 2)
        label = "NORMAL"
        fault_type = "NONE"

        r = rng.random()
        if r < 0.05:
            # Subtle or medium SPIKE (not just 13 deg, but 2.5 - 5.0 deg)
            spike = rng.uniform(2.5, 6.0) if subtle_faults else rng.uniform(6.0, 12.0)
            temp_c += spike
            label = "FAULT"
            fault_type = "SPIKE"
        elif r < 0.09:
            # Intermittent FREEZE (flatline for only 3-5 samples)
            temp_c = 26.4
            label = "FAULT"
            fault_type = "FREEZE"
        elif r < 0.13:
            # Low-SNR NOISE (unphysical jitter of +/- 2.0 to 3.5 deg)
            noise_val = rng.choice([-1, 1]) * (rng.uniform(2.0, 3.8) if subtle_faults else rng.uniform(4.5, 8.0))
            temp_c += noise_val
            label = "FAULT"
            fault_type = "NOISE"
        elif r < 0.18:
            # Genuine EXTREME WEATHER with imperfect cross-channel correlation (wind gust, cloud shadow)
            if rng.random() < 0.5:
                temp_c -= rng.uniform(4.5, 8.0)
                pressure_hpa += rng.uniform(1.5, 3.5)
                humidity_rh = min(98.0, humidity_rh + rng.uniform(12.0, 25.0))
            else:
                temp_c += rng.uniform(4.0, 7.5)
                pressure_hpa -= rng.uniform(1.0, 3.0)
                humidity_rh = max(12.0, humidity_rh - rng.uniform(10.0, 20.0))
            label = "EXTREME_WEATHER"
            ground_truth_temp = round(temp_c, 2)
        elif r < 0.23:
            # Subtle slow DRIFT (accumulating 0.3 deg per step)
            drift_accumulation += (0.3 if subtle_faults else 1.2)
            temp_c += drift_accumulation
            label = "FAULT"
            fault_type = "DRIFT"
        elif r < 0.27:
            # Small STEP SHIFT (1.8 - 3.2 deg)
            shift = rng.uniform(1.8, 3.2) if subtle_faults else rng.uniform(4.0, 7.0)
            temp_c += shift
            label = "FAULT"
            fault_type = "STEP_SHIFT"
        else:
            drift_accumulation *= 0.85

        dataset.append({
            "obs_id": i + 1,
            "station_id": "benchmark-aws-01",
            "timestamp": ts.isoformat(),
            "temperature_c": float(round(temp_c, 2)),
            "pressure_hpa": float(round(pressure_hpa, 2)),
            "humidity_rh": float(round(humidity_rh, 2)),
            "edge_state": "NORMAL",
            "ground_truth_label": label,
            "ground_truth_fault_type": fault_type,
            "ground_truth_temp": ground_truth_temp,
        })

    return dataset


async def run_stress_eval(
    stream: List[Dict[str, Any]],
    neighbor_noise_sigma: float = 0.4,
    noisy_neighbors: bool = False,
) -> Dict[str, Any]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(AppBase.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    warm_up()

    rng_neighbor = random.Random(999)

    async with Session() as db:
        # Seed stations
        stations = [
            Station(station_id="benchmark-aws-01", name="AWS 1", latitude=37.77, longitude=-122.41, elevation_m=100.0, status="ACTIVE"),
            Station(station_id="benchmark-aws-02", name="AWS 2", latitude=37.78, longitude=-122.42, elevation_m=110.0, status="ACTIVE"),
            Station(station_id="benchmark-aws-03", name="AWS 3", latitude=37.76, longitude=-122.40, elevation_m=90.0, status="ACTIVE"),
        ]
        db.add_all(stations)
        await db.commit()

        tp = fp = fn = tn = 0
        weather_total = weather_preserved = 0
        rmse_sq_sum = 0.0
        rmse_count = 0
        latencies = []

        t_start = time.perf_counter()

        for item in stream:
            gt_label = item["ground_truth_label"]
            gt_temp = item.get("ground_truth_temp")

            ts = datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00"))

            # Store raw obs
            raw_obs = await store_raw_observation(db, {
                "station_id": item["station_id"],
                "timestamp": ts,
                "temperature_c": item["temperature_c"],
                "pressure_hpa": item["pressure_hpa"],
                "humidity_rh": item["humidity_rh"],
                "edge_state": item["edge_state"],
            })

            # Store neighbors (with optional neighbor noise / occasional neighbor blip)
            for s_id in ("benchmark-aws-02", "benchmark-aws-03"):
                n_jitter = rng_neighbor.gauss(0, neighbor_noise_sigma)
                if noisy_neighbors and rng_neighbor.random() < 0.03:
                    n_jitter += rng_neighbor.choice([-1, 1]) * 2.5  # Neighbor had a micro-anomaly
                n_temp = round(float(gt_temp if gt_temp is not None else item["temperature_c"]) + n_jitter, 2)

                n_raw = await store_raw_observation(db, {
                    "station_id": s_id,
                    "timestamp": ts,
                    "temperature_c": n_temp,
                    "pressure_hpa": item["pressure_hpa"],
                    "humidity_rh": item["humidity_rh"],
                    "edge_state": "NORMAL",
                })
                db.add(TrustedObservation(
                    raw_obs_id=n_raw.id,
                    station_id=s_id,
                    timestamp=ts,
                    t_trusted=n_temp,
                    p_trusted=item["pressure_hpa"],
                    rh_trusted=item["humidity_rh"],
                    t_source="RAW",
                    p_source="RAW",
                    rh_source="RAW",
                    physics_validated=True,
                ))
            await db.commit()

            item_packet = dict(item)
            item_packet["obs_id"] = raw_obs.id

            t0 = time.perf_counter()
            result = await process_observation(item_packet, db)
            latencies.append((time.perf_counter() - t0) * 1000.0)

            predicted_fault = result.state in ("FAULT", "SUSPECT", "RECONSTRUCTED", "DO_NOT_HEAL")

            if gt_label == "EXTREME_WEATHER":
                weather_total += 1
                if result.state in ("VALID", "SUSPECT") and not result.physics_evidence.violations:
                    weather_preserved += 1

            if gt_label == "FAULT":
                if predicted_fault:
                    tp += 1
                else:
                    fn += 1
            elif gt_label == "NORMAL":
                if predicted_fault:
                    fp += 1
                else:
                    tn += 1

            if result.state == "RECONSTRUCTED" and gt_temp is not None and result.spatial_evidence.kriging_estimate is not None:
                healed_val = result.spatial_evidence.kriging_estimate
                rmse_sq_sum += (healed_val - gt_temp) ** 2
                rmse_count += 1

        total_elapsed = time.perf_counter() - t_start

    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = 2 * precision * recall / max(1e-9, precision + recall)
    preservation_rate = weather_preserved / max(1, weather_total) if weather_total > 0 else 1.0
    fa_per_1000 = (fp / max(1, tn + fp)) * 1000.0
    healing_rmse = math.sqrt(rmse_sq_sum / rmse_count) if rmse_count > 0 else None

    # Percentiles
    latencies.sort()
    p50 = latencies[int(len(latencies) * 0.50)]
    p95 = latencies[int(len(latencies) * 0.95)]
    p99 = latencies[int(len(latencies) * 0.99)]

    await engine.dispose()

    return {
        "num_samples": len(stream),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "false_alarms_per_1000": round(fa_per_1000, 2),
        "preservation_rate": round(preservation_rate, 4),
        "healing_rmse": round(healing_rmse, 4) if healing_rmse else None,
        "avg_latency_ms": round(sum(latencies) / len(latencies), 2),
        "p50_latency_ms": round(p50, 2),
        "p95_latency_ms": round(p95, 2),
        "p99_latency_ms": round(p99, 2),
        "total_elapsed_s": round(total_elapsed, 2),
        "throughput_obs_per_s": round(len(stream) / total_elapsed, 1),
    }


async def main():
    print("\n" + "=" * 70)
    print("  ATMOSENSE AI — BRUTALLY HONEST EMPIRICAL STRESS & SCALE TEST")
    print("=" * 70)

    # Test 1: Standard Synthetic Benchmark at Scale (N = 2,000)
    print("\n[TEST 1] Standard Synthetic Benchmark (N = 2,000, Seed = 42)")
    from app.benchmark.dataset_generator import generate_synthetic_benchmark_stream
    std_stream = generate_synthetic_benchmark_stream(num_samples=2000, seed=42)
    res_std = await run_stress_eval(std_stream, neighbor_noise_sigma=0.4, noisy_neighbors=False)
    print(f"  Samples       : {res_std['num_samples']}")
    print(f"  TP / FP / FN / TN : {res_std['tp']} / {res_std['fp']} / {res_std['fn']} / {res_std['tn']}")
    print(f"  Precision     : {res_std['precision']:.4f}")
    print(f"  Recall        : {res_std['recall']:.4f}")
    print(f"  F1 Score      : {res_std['f1']:.4f}")
    print(f"  False Alarms  : {res_std['false_alarms_per_1000']:.2f} / 1,000")
    print(f"  Preservation  : {res_std['preservation_rate']:.4f}")
    print(f"  Healing RMSE  : {res_std['healing_rmse']} deg C")
    print(f"  Latency (P50/P95/P99): {res_std['p50_latency_ms']} / {res_std['p95_latency_ms']} / {res_std['p99_latency_ms']} ms")
    print(f"  Throughput    : {res_std['throughput_obs_per_s']} obs/sec")

    # Test 2: Stress Test — Subtle Low-SNR Faults & Sensor Noise (N = 2,000)
    print("\n[TEST 2] Stress Test: Subtle Faults (1.8-3.2 deg C shifts, 0.3 deg C drift) + Sensor Noise (sigma = 0.8 deg C)")
    subtle_stream = generate_messy_realworld_stream(num_samples=2000, seed=777, subtle_faults=True, sensor_noise_sigma=0.8)
    res_subtle = await run_stress_eval(subtle_stream, neighbor_noise_sigma=0.6, noisy_neighbors=False)
    print(f"  Samples       : {res_subtle['num_samples']}")
    print(f"  TP / FP / FN / TN : {res_subtle['tp']} / {res_subtle['fp']} / {res_subtle['fn']} / {res_subtle['tn']}")
    print(f"  Precision     : {res_subtle['precision']:.4f}")
    print(f"  Recall        : {res_subtle['recall']:.4f}")
    print(f"  F1 Score      : {res_subtle['f1']:.4f}")
    print(f"  False Alarms  : {res_subtle['false_alarms_per_1000']:.2f} / 1,000")
    print(f"  Preservation  : {res_subtle['preservation_rate']:.4f}")
    print(f"  Healing RMSE  : {res_subtle['healing_rmse']} deg C")
    print(f"  Latency (P50/P95/P99): {res_subtle['p50_latency_ms']} / {res_subtle['p95_latency_ms']} / {res_subtle['p99_latency_ms']} ms")

    # Test 3: Adversarial Test — Dirty Neighbors + Heavy Noise (N = 2,000)
    print("\n[TEST 3] Adversarial Test: Dirty Neighbors (sigma=1.2 deg C + 3% neighbor glitches) + Subtle Faults")
    adv_stream = generate_messy_realworld_stream(num_samples=2000, seed=888, subtle_faults=True, sensor_noise_sigma=1.0)
    res_adv = await run_stress_eval(adv_stream, neighbor_noise_sigma=1.2, noisy_neighbors=True)
    print(f"  Samples       : {res_adv['num_samples']}")
    print(f"  TP / FP / FN / TN : {res_adv['tp']} / {res_adv['fp']} / {res_adv['fn']} / {res_adv['tn']}")
    print(f"  Precision     : {res_adv['precision']:.4f}")
    print(f"  Recall        : {res_adv['recall']:.4f}")
    print(f"  F1 Score      : {res_adv['f1']:.4f}")
    print(f"  False Alarms  : {res_adv['false_alarms_per_1000']:.2f} / 1,000")
    print(f"  Preservation  : {res_adv['preservation_rate']:.4f}")
    print(f"  Healing RMSE  : {res_adv['healing_rmse']} deg C")

    # Test 4: 5,000 Sample Scale Run
    print("\n[TEST 4] Scale Run (N = 5,000 Synthetic Samples)")
    large_stream = generate_synthetic_benchmark_stream(num_samples=5000, seed=999)
    res_large = await run_stress_eval(large_stream, neighbor_noise_sigma=0.4, noisy_neighbors=False)
    print(f"  Samples       : {res_large['num_samples']}")
    print(f"  TP / FP / FN / TN : {res_large['tp']} / {res_large['fp']} / {res_large['fn']} / {res_large['tn']}")
    print(f"  Precision     : {res_large['precision']:.4f}")
    print(f"  Recall        : {res_large['recall']:.4f}")
    print(f"  F1 Score      : {res_large['f1']:.4f}")
    print(f"  False Alarms  : {res_large['false_alarms_per_1000']:.2f} / 1,000")
    print(f"  Preservation  : {res_large['preservation_rate']:.4f}")
    print(f"  Healing RMSE  : {res_large['healing_rmse']} deg C")
    print(f"  Latency (P50/P95/P99): {res_large['p50_latency_ms']} / {res_large['p95_latency_ms']} / {res_large['p99_latency_ms']} ms")
    print(f"  Total Duration: {res_large['total_elapsed_s']} s ({res_large['throughput_obs_per_s']} obs/s)")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
