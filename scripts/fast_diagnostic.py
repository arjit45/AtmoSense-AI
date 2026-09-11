"""Fast Diagnostic & Benchmark Verification Test (1,000 to 10,000 samples).
Prints per-batch progress and exact empirical confusion matrix.
"""
import asyncio
import math
import os
import random
import sys
import time
from typing import Any, Dict, List

_BACKEND_ROOT = os.path.join(os.path.dirname(__file__), "..", "apps", "backend")
sys.path.insert(0, _BACKEND_ROOT)
os.environ["ENV"] = "testing"
os.environ["JWT_SECRET_KEY"] = "fast_diag_key_1234567890"

from app.pipeline.temporal.temporal_qc import temporal_qc
from app.pipeline.physics.physics_qc import physics_qc
from app.pipeline.hypothesis.hypothesis_engine import evaluate_hypothesis
from app.pipeline.hypothesis.ml_classifier import warm_up
from app.pipeline.results import SpatialEvidence, BehaviourEvidence
from app.pipeline.healing.tier2_ridge import reconstruct_tier2_ridge


async def run_diag(num_samples: int = 5000, seed: int = 42, noise_sigma: float = 0.4, subtle: bool = False, noisy_neighbors: bool = False):
    rng = random.Random(seed)
    warm_up()

    tp = fp = fn = tn = 0
    weather_total = weather_preserved = 0
    rmse_sq_sum = 0.0
    rmse_count = 0
    cusum_state = {"s_plus": 0.0, "s_minus": 0.0}

    history_t, history_p, history_rh = [], [], []
    base_temp, base_p, base_rh = 20.0, 1013.25, 60.0
    drift, step_offset = 0.0, 0.0

    t_start = time.perf_counter()

    for i in range(num_samples):
        hour = (i * 5 // 60) % 24
        diurnal_t = 4.0 * math.sin((hour - 8) * math.pi / 12.0)
        diurnal_rh = -10.0 * math.sin((hour - 8) * math.pi / 12.0)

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
            t_val += rng.uniform(2.5, 5.0) if subtle else rng.choice([6.5, 8.5, 11.0])
            gt_label = "FAULT"
        elif r < 0.09:
            t_val = 28.5
            gt_label = "FAULT"
        elif r < 0.13:
            t_val += rng.choice([-1, 1]) * (rng.uniform(2.0, 3.5) if subtle else rng.uniform(4.5, 8.0))
            gt_label = "FAULT"
        elif r < 0.18:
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
            drift += (0.25 if subtle else 1.0)
            t_val += drift
            gt_label = "FAULT"
        elif r < 0.27:
            t_val += rng.uniform(1.8, 3.0) if subtle else rng.choice([4.2, 5.5, 7.0])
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

        physics_ev = await physics_qc(obs, prev_obs)
        temporal_ev = await temporal_qc(obs, history_t, history_p, history_rh, cusum_state)
        cusum_state = {"s_plus": temporal_ev.cusum_sp, "s_minus": temporal_ev.cusum_sm}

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
        behaviour_ev = BehaviourEvidence(
            freeze_flag=(temporal_ev.persistence_score > 0.85),
            noise_score=0.0,
            behaviour_score=1.0,
        )

        hypo = evaluate_hypothesis(physics=physics_ev, temporal=temporal_ev, spatial=spatial_ev, behaviour=behaviour_ev)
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

    print(f"  [DONE in {elapsed:.2f}s | {num_samples/elapsed:.1f} obs/s]")
    print(f"  Samples: {num_samples} | TP: {tp} | FP: {fp} | FN: {fn} | TN: {tn}")
    print(f"  Precision: {precision:.4f} | Recall: {recall:.4f} | F1: {f1:.4f}")
    print(f"  False Alarms / 1,000: {fa_rate:.2f} | Preservation: {pres_rate:.4f} | RMSE: {rmse:.4f} deg C\n")


async def main():
    print("\n--- FAST DIAGNOSTIC RUNS ---")
    print("\nScenario A: Standard Synthetic (N = 5,000, Clean Noise sigma=0.4 deg C)")
    await run_diag(num_samples=5000, seed=42, noise_sigma=0.4, subtle=False, noisy_neighbors=False)

    print("Scenario B: Subtle Low-SNR Faults (N = 5,000, Moderate Noise sigma=0.8 deg C)")
    await run_diag(num_samples=5000, seed=123, noise_sigma=0.8, subtle=True, noisy_neighbors=False)

    print("Scenario C: Adversarial Noisy Neighbors (N = 5,000, Heavy Noise sigma=1.0 deg C + 2% glitched neighbors)")
    await run_diag(num_samples=5000, seed=999, noise_sigma=1.0, subtle=True, noisy_neighbors=True)


if __name__ == "__main__":
    asyncio.run(main())
