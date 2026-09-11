"""Ultra-High Scale In-Memory Mathematical Stress Test (100,000 to 1,000,000 samples).

Tests the algorithmic core of AtmoSense AI (Temporal CUSUM, Z-score, Physics QC,
Hypothesis Engine, ML Classifier, Ridge Self-Healing) at 100k - 1M scale without DB I/O bottleneck.
"""
import asyncio
import math
import os
import random
import sys
import time
from typing import Any, Dict, List, Tuple

_BACKEND_ROOT = os.path.join(os.path.dirname(__file__), "..", "apps", "backend")
sys.path.insert(0, _BACKEND_ROOT)
os.environ["ENV"] = "testing"
os.environ["JWT_SECRET_KEY"] = "million_scale_test_key_1234567890"

from app.pipeline.temporal.temporal_qc import temporal_qc
from app.pipeline.physics.physics_qc import physics_qc
from app.pipeline.hypothesis.hypothesis_engine import evaluate_hypothesis
from app.pipeline.hypothesis.ml_classifier import warm_up
from app.pipeline.results import SpatialEvidence, BehaviourEvidence, TemporalEvidence, PhysicsEvidence
from app.pipeline.healing.tier2_ridge import reconstruct_tier2_ridge


async def run_million_scale_sim(
    num_samples: int = 100000,
    seed: int = 42,
    noise_sigma: float = 0.4,
    subtle_faults: bool = False,
    noisy_neighbors: bool = False,
):
    rng = random.Random(seed)
    warm_up()

    tp = fp = fn = tn = 0
    weather_total = weather_preserved = 0
    rmse_sq_sum = 0.0
    rmse_count = 0
    cusum_state = {"s_plus": 0.0, "s_minus": 0.0}

    # Rolling histories
    history_t: List[float] = []
    history_p: List[float] = []
    history_rh: List[float] = []

    base_temp = 20.0
    base_p = 1013.25
    base_rh = 60.0
    drift = 0.0
    step_offset = 0.0

    t_start = time.perf_counter()

    for i in range(num_samples):
        hour = (i * 5 // 60) % 24
        diurnal_t = 4.0 * math.sin((hour - 8) * math.pi / 12.0)
        diurnal_rh = -10.0 * math.sin((hour - 8) * math.pi / 12.0)

        # Baseline noise
        t_clean = base_temp + diurnal_t + rng.gauss(0, noise_sigma)
        p_clean = base_p + rng.gauss(0, 0.6)
        rh_clean = max(10.0, min(95.0, base_rh + diurnal_rh + rng.gauss(0, 1.0)))

        t_val = t_clean + step_offset
        p_val = p_clean
        rh_val = rh_clean
        gt_temp = round(t_clean, 2)
        gt_label = "NORMAL"

        r = rng.random()
        if r < 0.05:
            # SPIKE
            spike = rng.uniform(2.5, 5.0) if subtle_faults else rng.choice([6.5, 8.5, 11.0])
            t_val += spike
            gt_label = "FAULT"
        elif r < 0.09:
            # FREEZE
            t_val = 28.5
            gt_label = "FAULT"
        elif r < 0.13:
            # NOISE
            noise_v = rng.choice([-1, 1]) * (rng.uniform(2.0, 3.5) if subtle_faults else rng.uniform(4.5, 8.0))
            t_val += noise_v
            gt_label = "FAULT"
        elif r < 0.18:
            # EXTREME WEATHER
            if rng.random() < 0.5:
                t_val -= 6.5
                p_val += 3.0
                rh_val = min(98.0, rh_val + 20.0)
            else:
                t_val += 6.5
                p_val -= 2.5
                rh_val = max(10.0, rh_val - 18.0)
            gt_label = "EXTREME_WEATHER"
            gt_temp = round(t_val, 2)
        elif r < 0.23:
            # DRIFT
            drift += (0.25 if subtle_faults else 1.0)
            t_val += drift
            gt_label = "FAULT"
        elif r < 0.27:
            # STEP SHIFT
            shift = rng.uniform(1.8, 3.0) if subtle_faults else rng.choice([4.2, 5.5, 7.0])
            t_val += shift
            gt_label = "FAULT"
        else:
            drift *= 0.88

        obs = {
            "station_id": "sim-aws-01",
            "temperature_c": round(t_val, 2),
            "pressure_hpa": round(p_val, 2),
            "humidity_rh": round(rh_val, 2),
            "edge_state": "NORMAL",
        }
        prev_obs = {
            "temperature_c": history_t[-1] if history_t else 20.0,
            "pressure_hpa": history_p[-1] if history_p else 1013.25,
            "humidity_rh": history_rh[-1] if history_rh else 60.0,
        }

        # 1. Physics QC
        physics_ev = await physics_qc(obs, prev_obs)

        # 2. Temporal QC
        temporal_ev = await temporal_qc(obs, history_t, history_p, history_rh, cusum_state)
        # update cusum
        cusum_state = {"s_plus": temporal_ev.cusum_sp, "s_minus": temporal_ev.cusum_sm}

        # 3. Spatial Evidence (simulated neighbors)
        n_jitter = rng.gauss(0, 0.4 if not noisy_neighbors else 1.2)
        if noisy_neighbors and rng.random() < 0.02:
            n_jitter += rng.choice([-1, 1]) * 2.5
        n_est = gt_temp + n_jitter
        spatial_residual = abs(t_val - n_est)
        spatial_ev = SpatialEvidence(
            spatial_residual=spatial_residual,
            neighbour_count=3,
            spatial_score=max(0.0, 1.0 - (spatial_residual / 5.0)),
            kriging_estimate=n_est,
            kriging_variance=0.1,
            io_time_s=0.0,
        )

        # 4. Behaviour Evidence
        behaviour_ev = BehaviourEvidence(
            freeze_flag=(temporal_ev.persistence_score > 0.85),
            noise_score=0.0,
            behaviour_score=1.0,
        )

        # 5. Hypothesis Engine
        hypo = evaluate_hypothesis(
            physics=physics_ev,
            temporal=temporal_ev,
            spatial=spatial_ev,
            behaviour=behaviour_ev,
        )

        predicted_fault = hypo.state in ("FAULT", "SUSPECT", "RECONSTRUCTED", "DO_NOT_HEAL")

        if gt_label == "EXTREME_WEATHER":
            weather_total += 1
            if hypo.state in ("VALID", "SUSPECT") and not physics_ev.violations:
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

        if predicted_fault and len(history_t) >= 3:
            healed, _ = reconstruct_tier2_ridge("temperature_c", history_t, history_p, history_rh)
            if healed is not None:
                rmse_sq_sum += (healed - gt_temp) ** 2
                rmse_count += 1

        # Maintain rolling histories (limit to 50)
        history_t.append(t_val)
        history_p.append(p_val)
        history_rh.append(rh_val)
        if len(history_t) > 50:
            history_t.pop(0)
            history_p.pop(0)
            history_rh.pop(0)

    elapsed = time.perf_counter() - t_start
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = 2 * precision * recall / max(1e-9, precision + recall)
    pres_rate = weather_preserved / max(1, weather_total) if weather_total > 0 else 1.0
    fa_rate = (fp / max(1, tn + fp)) * 1000.0
    rmse = math.sqrt(rmse_sq_sum / rmse_count) if rmse_count > 0 else 0.0

    return {
        "num_samples": num_samples,
        "elapsed_s": round(elapsed, 2),
        "throughput_obs_per_s": round(num_samples / max(1e-6, elapsed), 1),
        "avg_latency_us": round((elapsed / num_samples) * 1e6, 2),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(precision, 5),
        "recall": round(recall, 5),
        "f1": round(f1, 5),
        "false_alarms_per_1000": round(fa_rate, 3),
        "preservation_rate": round(pres_rate, 5),
        "healing_rmse": round(rmse, 4),
    }


async def main():
    print("\n" + "=" * 75)
    print("  ATMOSENSE AI — ULTRA-SCALE IN-MEMORY MATHEMATICAL VERIFICATION")
    print("=" * 75)

    # 100k samples standard
    print("\n[RUN 1] 100,000 Samples — Standard Synthetic Stream", flush=True)
    print("\n[RUN 1] 100,000 Samples -- Standard Synthetic Stream", flush=True)
    r100k = await run_million_scale_sim(100000, seed=42, noise_sigma=0.4, subtle_faults=False, noisy_neighbors=False)
    for k, v in r100k.items():
        print(f"  {k:<25}: {v}", flush=True)

    # 100k samples subtle/messy
    print("\n[RUN 2] 100,000 Samples -- Realistic Subtle Faults + Dirty Noise (sigma = 0.8 deg C)", flush=True)
    r100k_messy = await run_million_scale_sim(100000, seed=123, noise_sigma=0.8, subtle_faults=True, noisy_neighbors=False)
    for k, v in r100k_messy.items():
        print(f"  {k:<25}: {v}", flush=True)

    # 100k samples adversarial
    print("\n[RUN 3] 100,000 Samples -- Adversarial Noisy Neighbors (sigma = 1.2 deg C + 2% glitched neighbors)", flush=True)
    r100k_adv = await run_million_scale_sim(100000, seed=999, noise_sigma=1.0, subtle_faults=True, noisy_neighbors=True)
    for k, v in r100k_adv.items():
        print(f"  {k:<25}: {v}", flush=True)

    # 1,000,000 samples standard
    print("\n[RUN 4] 1,000,000 Samples (ONE MILLION) -- Full Scale Stream", flush=True)
    r1m = await run_million_scale_sim(1000000, seed=777, noise_sigma=0.4, subtle_faults=False, noisy_neighbors=False)
    for k, v in r1m.items():
        print(f"  {k:<25}: {v}", flush=True)

    print("\n" + "=" * 75 + "\n", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
