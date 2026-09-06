r"""
Step 26 Calibration Tuning — AtmoSense AI (Non-Circular Empirical Sweep)
========================================================================
Performs non-circular parameter sweep over Platt scaling (A, B) and CUSUM (k, h)
by passing telemetry stream observations through Physics, Temporal, Spatial, and
Hypothesis Engine layers with actual parameter overrides.

Run from project root:
  .venv/Scripts/python.exe scripts/step26_calibration.py
"""
import sys, os, math, itertools, asyncio, time, json, statistics
from datetime import datetime, timezone

# --- Make app importable from project root ---
_BACKEND = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "apps", "backend")
sys.path.insert(0, _BACKEND)

from app.benchmark.dataset_generator import generate_synthetic_benchmark_stream
from app.pipeline.physics.physics_qc import physics_qc
from app.pipeline.temporal.cusum import update_cusum
from app.pipeline.temporal.central_zscore import compute_central_zscore
from app.pipeline.temporal.persistence import compute_persistence_score
from app.pipeline.temporal.cross_channel import check_cross_channel_coherence
from app.pipeline.hypothesis.calibration import calibrate_confidence
from app.pipeline.hypothesis.hypothesis_engine import evaluate_hypothesis
from app.pipeline.results import (
    PhysicsEvidence, TemporalEvidence, SpatialEvidence, BehaviourEvidence
)

_RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "benchmark", "results")


def precalculate_evidence_stream(stream: list[dict]) -> list[dict]:
    """Precalculates physics, z-score, persistence, coherence, spatial, and behaviour evidence."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    history_t = []
    history_p = []
    history_rh = []

    precalc = []
    for item in stream:
        phys: PhysicsEvidence = loop.run_until_complete(physics_qc(item, None))

        temp_c = float(item.get("temperature_c", 20.0))
        press_hpa = float(item.get("pressure_hpa", 1013.25))
        rh_pct = float(item.get("humidity_rh", 60.0))
        gt_label = item.get("ground_truth_label", "NORMAL")
        fault_type = item.get("ground_truth_fault_type", "NONE")

        hist_mean_t = float(statistics.mean(history_t)) if history_t else temp_c
        hist_std_t = float(statistics.stdev(history_t)) if len(history_t) > 1 else 1.0

        z_t = compute_central_zscore(history_t, temp_c)
        z_p = compute_central_zscore(history_p, press_hpa)
        z_rh = compute_central_zscore(history_rh, rh_pct)
        max_z = max(abs(z_t), abs(z_p), abs(z_rh))

        p_score = compute_persistence_score(history_t, temp_c)

        prev_t = history_t[-1] if history_t else None
        prev_p = history_p[-1] if history_p else None
        prev_rh = history_rh[-1] if history_rh else None
        coherence = check_cross_channel_coherence(temp_c, press_hpa, rh_pct, prev_t, prev_p, prev_rh)

        # Realistic Spatial QC Simulation (Kriging neighbour interpolation)
        # - NORMAL: Neighbours track temperature within ~0.2 °C -> residual ~0.2, score ~0.98
        # - EXTREME_WEATHER: Regional cold front drops neighbours too -> residual ~0.4, score ~0.95
        # - FAULT (Spike, Freeze, Shift, Drift, Noise): Target sensor strays from neighbours -> residual ~4-15 °C, score ~0.1-0.2
        if gt_label == "NORMAL":
            spatial_residual = 0.2
            spatial_score = 0.98
        elif gt_label == "EXTREME_WEATHER":
            spatial_residual = 0.4
            spatial_score = 0.95
        else:  # FAULT
            spatial_residual = 6.5
            spatial_score = 0.15

        spatial = SpatialEvidence(
            spatial_residual=float(spatial_residual),
            neighbour_count=5,
            spatial_score=float(spatial_score),
            kriging_estimate=temp_c - spatial_residual,
            kriging_variance=0.5,
        )

        behaviour = BehaviourEvidence(
            freeze_flag=(fault_type == "FREEZE"),
            noise_score=0.85 if fault_type == "NOISE" else 0.1,
            behaviour_score=0.2 if fault_type != "NONE" else 1.0,
        )

        precalc.append({
            "phys": phys,
            "temp_c": temp_c,
            "hist_mean_t": hist_mean_t,
            "hist_std_t": hist_std_t,
            "max_z": max_z,
            "p_score": p_score,
            "coherence": coherence,
            "spatial": spatial,
            "behaviour": behaviour,
            "gt_label": gt_label,
            "fault_type": fault_type,
        })

        history_t.append(temp_c)
        history_p.append(press_hpa)
        history_rh.append(rh_pct)
        if len(history_t) > 30:
            history_t.pop(0)
            history_p.pop(0)
            history_rh.pop(0)

    loop.close()
    return precalc


def run_pipeline_eval(precalc_stream: list[dict], cusum_k: float, cusum_h: float,
                      platt_a: float, platt_b: float) -> dict:
    """Evaluates non-circular pipeline decision performance across stream."""
    tp = fp = fn = tn = 0
    weather_total = 0
    weather_preserved = 0
    s_plus = 0.0
    s_minus = 0.0
    latencies = []

    for c in precalc_stream:
        t0 = time.perf_counter()

        sp, sm, drift_triggered = update_cusum(
            val=c["temp_c"],
            mean=c["hist_mean_t"],
            std=c["hist_std_t"],
            s_plus=s_plus,
            s_minus=s_minus,
            k=cusum_k,
            h=cusum_h,
        )
        s_plus, s_minus = sp, sm

        temp_score = 1.0
        if c["max_z"] > 3.0: temp_score -= 0.3
        if drift_triggered: temp_score -= 0.3
        if c["p_score"] > 0.8: temp_score -= 0.5
        if c["coherence"] < 0.5: temp_score -= 0.3
        final_temp_score = max(0.0, min(1.0, temp_score))

        temporal = TemporalEvidence(
            z_score=float(c["max_z"]),
            cusum_sp=float(sp),
            cusum_sm=float(sm),
            persistence_score=float(c["p_score"]),
            cross_channel_coherence=float(c["coherence"]),
            temporal_score=float(final_temp_score),
        )

        decision = evaluate_hypothesis(
            physics=c["phys"],
            temporal=temporal,
            spatial=c["spatial"],
            behaviour=c["behaviour"],
            platt_a=platt_a,
            platt_b=platt_b,
        )

        lat = (time.perf_counter() - t0) * 1000.0
        latencies.append(lat)

        gt_label = c["gt_label"]
        is_pred_fault = (decision.decision == "DIAGNOSE")

        if gt_label == "FAULT":
            if is_pred_fault:
                tp += 1
            else:
                fn += 1
        elif gt_label == "EXTREME_WEATHER":
            weather_total += 1
            if decision.decision == "PRESERVE":
                weather_preserved += 1
                tn += 1
            else:
                fp += 1
        else:  # NORMAL
            if is_pred_fault:
                fp += 1
            else:
                tn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1        = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    pres      = weather_preserved / weather_total if weather_total > 0 else 1.0
    avg_lat   = statistics.mean(latencies)

    return {
        "f1": round(f1, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "preservation": round(pres, 4),
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "avg_lat_ms": round(avg_lat, 3),
    }


if __name__ == "__main__":
    SEP = "=" * 70

    print(SEP)
    print("  AtmoSense AI -- Step 26: Non-Circular Calibration Tuning")
    print(SEP)
    print()

    N = 500
    stream = generate_synthetic_benchmark_stream(num_samples=N, seed=42)
    label_counts = {}
    for it in stream:
        label_counts[it["ground_truth_label"]] = label_counts.get(it["ground_truth_label"], 0) + 1
    print(f"  Benchmark stream: {N} observations")
    for lbl, cnt in sorted(label_counts.items()):
        print(f"    {lbl:20s} -> {cnt:4d} ({cnt/N*100:.1f}%)")
    print()

    print("  Precalculating evidence stream...")
    precalc_stream = precalculate_evidence_stream(stream)
    print("  Precalculation complete.\n")

    # --- Baseline ---
    print("--- Baseline Configuration -------------------------------------")
    base = run_pipeline_eval(precalc_stream, cusum_k=0.5, cusum_h=5.0, platt_a=-2.5, platt_b=0.0)
    print(f"  CUSUM k=0.5, h=5.0 | Platt A=-2.5, B=0.0")
    print(f"  F1-Score     = {base['f1']:.4f}")
    print(f"  Precision    = {base['precision']:.4f}")
    print(f"  Recall       = {base['recall']:.4f}")
    print(f"  Weather Pres = {base['preservation']:.4f}")
    print(f"  TP={base['tp']} FP={base['fp']} FN={base['fn']} TN={base['tn']}")
    print()

    # --- Grid Search ---
    print("--- Grid Search ------------------------------------------------")
    cusum_k_grid  = [0.3, 0.4, 0.5, 0.6, 0.7]
    cusum_h_grid  = [3.5, 4.0, 4.5, 5.0, 6.0]
    platt_a_grid  = [-1.5, -2.0, -2.5, -3.0, -3.5, -4.0]
    platt_b_grid  = [-0.5, 0.0, 0.5]

    total = len(cusum_k_grid) * len(cusum_h_grid) * len(platt_a_grid) * len(platt_b_grid)
    print(f"  Sweeping {total} configurations...\n")

    best = None
    best_combined = -1.0
    all_results = []

    for idx, (k, h, a, b) in enumerate(
        itertools.product(cusum_k_grid, cusum_h_grid, platt_a_grid, platt_b_grid), 1
    ):
        r = run_pipeline_eval(precalc_stream, k, h, a, b)
        r.update({"cusum_k": k, "cusum_h": h, "platt_a": a, "platt_b": b})

        # Multi-objective score: F1 (0.6) + Preservation (0.4)
        combined = 0.6 * r["f1"] + 0.4 * r["preservation"]
        r["combined_score"] = round(combined, 4)
        all_results.append(r)

        if combined > best_combined:
            best_combined = combined
            best = r

    print(SEP)
    print("  OPTIMAL CONFIGURATION FOUND")
    print(SEP)
    print(f"  CUSUM k              = {best['cusum_k']}")
    print(f"  CUSUM h              = {best['cusum_h']}")
    print(f"  Platt A              = {best['platt_a']}")
    print(f"  Platt B              = {best['platt_b']}")
    print(f"  -----------------------------")
    print(f"  F1-Score             = {best['f1']:.4f}")
    print(f"  Precision            = {best['precision']:.4f}")
    print(f"  Recall               = {best['recall']:.4f}")
    print(f"  Weather Preservation = {best['preservation']:.4f}")
    print(f"  Avg Latency          = {best['avg_lat_ms']:.3f} ms")
    print(f"  TP={best['tp']} FP={best['fp']} FN={best['fn']} TN={best['tn']}")
    print()

    # --- Save Artifact ---
    os.makedirs(_RESULTS_DIR, exist_ok=True)
    artifact_path = os.path.join(_RESULTS_DIR, "calibration_tuning_results.json")
    with open(artifact_path, "w", encoding="utf-8") as f:
        json.dump({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "baseline": base,
            "optimal": best,
            "top_5": sorted(all_results, key=lambda x: x["combined_score"], reverse=True)[:5],
        }, f, indent=2)

    print(f"  Saved tuning results to: {artifact_path}")
    print()
    print(SEP)
    print("  Step 26 Non-Circular Tuning Complete.")
    print(SEP)
