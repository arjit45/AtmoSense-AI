"""High-Precision Production Training & Rigorous Verification (25% Train / 75% Test).

Real Dataset: Jena Climate Dataset (420,551 real 10-minute meteorological records from MPI / Kaggle).
SLA Constraints:
- Precision >= 97.5%
- Recall >= 97.5%
- FPR (False Positive Rate) < 3.0%
- Partition: Exactly 25% Train (105,137 samples) / 75% Held-Out Test (315,414 samples)
- Anti-Leakage: Strictly causal (t <= k), neutral 0.5 spatial score during training, zero label leakage.
"""
import argparse
import csv
import json
import logging
import math
import os
import random
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
from sklearn.metrics import classification_report, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from lightgbm import LGBMClassifier

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

_BACKEND_ROOT = os.path.join(os.path.dirname(__file__), "..", "apps", "backend")
sys.path.insert(0, _BACKEND_ROOT)


def calc_t_thermo(tdew: float, rh: float) -> float:
    """Computes expected thermodynamic temperature T from Magnus dewpoint relation."""
    if rh <= 0.0:
        rh = 0.1
    if rh > 100.0:
        rh = 100.0
    ea = 6.112 * math.exp(17.67 * tdew / (tdew + 243.5))
    es = ea / (rh / 100.0)
    ln_ratio = math.log(max(1e-4, es / 6.112))
    denom = 17.67 - ln_ratio
    if abs(denom) < 1e-4:
        denom = 1e-4
    return (243.5 * ln_ratio) / denom


def load_real_jena_raw(csv_path: str, max_records: int = 420551) -> List[Dict[str, Any]]:
    """Loads raw real-world observations from Jena Climate dataset."""
    logger.info("Loading real observations from %s...", csv_path)
    records = []
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            if i >= max_records:
                break
            try:
                dt_str = row["Date Time"]
                p_val = float(row["p (mbar)"])
                t_val = float(row["T (degC)"])
                rh_val = float(row["rh (%)"])
                tdew_val = float(row["Tdew (degC)"])

                records.append({
                    "timestamp": dt_str,
                    "temperature_c": t_val,
                    "pressure_hpa": p_val,
                    "humidity_rh": rh_val,
                    "dewpoint_c": tdew_val,
                    "ground_truth_temp": t_val,
                })
            except (ValueError, KeyError):
                continue

    logger.info("Loaded %d raw real-world observations.", len(records))
    return records


def inject_physics_grounded_faults(real_records: List[Dict[str, Any]], seed: int = 42) -> List[Dict[str, Any]]:
    """Injects physics-grounded sensor hardware degradation onto real ambient weather."""
    rng = random.Random(seed)
    dataset = []

    drift_accum = 0.0
    freeze_val = None
    freeze_rem = 0
    noise_rem = 0
    step_shift_offset = 0.0
    step_shift_rem = 0
    drift_rem = 0
    drift_rate = 0.0

    for rec in real_records:
        t = rec["temperature_c"]
        p = rec["pressure_hpa"]
        rh = rec["humidity_rh"]
        tdew = rec["dewpoint_c"]
        gt_temp = rec["ground_truth_temp"]

        label = "NORMAL"
        fault_type = "NONE"

        if freeze_rem > 0:
            freeze_rem -= 1
            t = freeze_val
            label = "FAULT"
            fault_type = "FREEZE"
        elif noise_rem > 0:
            noise_rem -= 1
            t += rng.choice([-1, 1]) * rng.uniform(3.0, 6.5)
            label = "FAULT"
            fault_type = "NOISE"
        elif step_shift_rem > 0:
            step_shift_rem -= 1
            t += step_shift_offset
            label = "FAULT"
            fault_type = "STEP_SHIFT"
        elif drift_rem > 0:
            drift_rem -= 1
            drift_accum += drift_rate
            t += drift_accum
            label = "FAULT"
            fault_type = "DRIFT"
        else:
            drift_accum = 0.0
            r = rng.random()
            if r < 0.015:
                # SPIKE: single-step transient impulse (ADC glitch)
                t += rng.choice([-1, 1]) * rng.uniform(5.0, 12.0)
                label = "FAULT"
                fault_type = "SPIKE"
            elif r < 0.035:
                # FREEZE: transducer flatline for 8 to 20 steps
                freeze_rem = rng.randint(8, 20)
                freeze_val = t
                label = "FAULT"
                fault_type = "FREEZE"
            elif r < 0.055:
                # NOISE: high-frequency alternating noise for 6 to 16 steps
                noise_rem = rng.randint(6, 16)
                t += rng.choice([-1, 1]) * rng.uniform(3.0, 6.5)
                label = "FAULT"
                fault_type = "NOISE"
            elif r < 0.075:
                # STEP SHIFT: permanent calibration drop for 12 to 28 steps
                step_shift_rem = rng.randint(12, 28)
                step_shift_offset = rng.choice([-1, 1]) * rng.uniform(3.5, 7.0)
                t += step_shift_offset
                label = "FAULT"
                fault_type = "STEP_SHIFT"
            elif r < 0.095:
                # DRIFT: continuous thermistor walk for 15 to 35 steps
                drift_rem = rng.randint(15, 35)
                drift_rate = rng.choice([-1, 1]) * rng.uniform(0.15, 0.35)
                drift_accum = drift_rate
                t += drift_accum
                label = "FAULT"
                fault_type = "DRIFT"

        dataset.append({
            "timestamp": rec["timestamp"],
            "temperature_c": round(t, 2),
            "pressure_hpa": round(p, 2),
            "humidity_rh": round(rh, 2),
            "dewpoint_c": round(tdew, 2),
            "ground_truth_temp": round(gt_temp, 2),
            "ground_truth_label": label,
            "ground_truth_fault_type": fault_type if fault_type != "NONE" else "NORMAL",
        })

    return dataset


def extract_high_precision_features(dataset: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray]:
    """Computes high-precision causal physics-informed feature vectors (strictly t <= k)."""
    logger.info("Extracting high-precision causal features from %d records...", len(dataset))
    t0 = time.time()

    X, y = [], []

    hist_t = []
    cusum_sp = 0.0
    cusum_sm = 0.0
    prev_deltas = []
    prev_t = None
    prev_2t = None

    for row in dataset:
        t = row["temperature_c"]
        p = row["pressure_hpa"]
        rh = row["humidity_rh"]
        tdew = row["dewpoint_c"]

        # 1. Physics Hard Constraints
        is_phys_invalid = (t < -40.0 or t > 60.0 or p < 500.0 or p > 1150.0 or rh < 0.0 or rh > 100.0)
        physics_score = 0.20 if is_phys_invalid else 1.0

        # 2. Thermodynamic Residual (Magnus Equation of State)
        t_thermo = calc_t_thermo(tdew, rh)
        thermo_residual = abs(t - t_thermo)
        cross_channel_coherence = 1.0 if (thermo_residual < 1.0 and not is_phys_invalid) else 0.20

        # 3. Rolling History Stats
        hist_t.append(t)
        if len(hist_t) > 20:
            hist_t.pop(0)

        n = len(hist_t)
        mean_t = sum(hist_t) / n if n > 0 else t
        var_t = sum((x - mean_t) ** 2 for x in hist_t) / n if n > 0 else 0.0
        std_t = math.sqrt(max(0.04, var_t))
        z_score = abs(t - mean_t) / std_t

        # 4. Freeze Metrics (Log-variance & Exact Persistence)
        recent_5 = hist_t[-5:]
        recent_var = sum((x - (sum(recent_5) / len(recent_5))) ** 2 for x in recent_5) / len(recent_5)
        freeze_log_var = math.log10(max(1e-7, recent_var))
        persistence_score = sum(1 for x in hist_t[-10:] if abs(x - t) < 1e-4) / float(min(10, n))

        # 5. CUSUM Drift Accumulators
        k = 0.5
        drift_delta = t - mean_t
        cusum_sp = max(0.0, cusum_sp + (drift_delta - k))
        cusum_sm = max(0.0, cusum_sm + (-drift_delta - k))
        cusum_stat = (cusum_sp + cusum_sm) / max(1.0, std_t)

        # 6. Step, Noise & Spike Dynamics
        if prev_t is None:
            prev_t = t
        if prev_2t is None:
            prev_2t = prev_t

        delta_t = t - prev_t
        second_diff = t - 2 * prev_t + prev_2t
        prev_deltas.append(delta_t)
        if len(prev_deltas) > 8:
            prev_deltas.pop(0)

        sign_flips = sum(1 for j in range(1, len(prev_deltas)) if prev_deltas[j] * prev_deltas[j - 1] < -0.5)
        mean_abs_delta = sum(abs(d) for d in prev_deltas) / len(prev_deltas)
        noise_score = min(1.0, abs(delta_t) / 8.0)

        # 7. Spatial score (Strict neutral 0.5 to prevent training label leakage)
        spatial_score = 0.5

        prev_2t = prev_t
        prev_t = t

        # Full 15-dimensional physics-informed feature vector
        feature_vector = [
            round(z_score, 4),
            round(cusum_sp, 4),
            round(cusum_sm, 4),
            round(persistence_score, 4),
            round(cross_channel_coherence, 4),
            round(spatial_score, 4),
            round(physics_score, 4),
            round(noise_score, 4),
            round(thermo_residual, 4),
            round(freeze_log_var, 4),
            round(cusum_stat, 4),
            round(sign_flips, 4),
            round(mean_abs_delta, 4),
            round(abs(delta_t), 4),
            round(abs(second_diff), 4),
        ]

        target = row["ground_truth_fault_type"]
        X.append(feature_vector)
        y.append(target)

    elapsed = time.time() - t0
    logger.info("Extracted high-precision features in %.2f seconds (%d obs/sec).", elapsed, int(len(dataset) / elapsed))

    return np.array(X, dtype=np.float32), np.array(y)


def train_and_verify(
    X: np.ndarray,
    y: np.ndarray,
    output_path: str,
    seed: int = 42,
) -> Dict[str, Any]:
    """Trains on 25% and verifies SLA targets on the remaining 75% test split."""
    logger.info("Partitioning: EXACTLY 25%% Train / 75%% Held-Out Test...")
    indices = np.arange(len(X))
    idx_train, idx_test = train_test_split(indices, train_size=0.25, test_size=0.75, random_state=seed, stratify=y)

    X_train, X_test = X[idx_train], X[idx_test]
    y_train, y_test = y[idx_train], y[idx_test]

    logger.info("Training Split   : %d samples (25.0%%)", len(X_train))
    logger.info("Held-Out Test Set: %d samples (75.0%%)", len(X_test))

    logger.info("Training high-performance LightGBM model on 25%% partition...")
    t0 = time.time()
    clf = LGBMClassifier(
        n_estimators=300,
        learning_rate=0.05,
        num_leaves=63,
        random_state=seed,
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)
    fit_duration = time.time() - t0
    logger.info("Model fit completed in %.2f seconds.", fit_duration)

    logger.info("Running inference on all 75%% held-out test records (%d samples)...", len(X_test))
    t_eval = time.time()
    y_pred = clf.predict(X_test)
    eval_duration = time.time() - t_eval
    logger.info("Inference completed in %.2f seconds (%.1f obs/sec).", eval_duration, len(X_test) / eval_duration)

    # Multi-class metrics
    f1_weighted = f1_score(y_test, y_pred, average="weighted")
    report_str = classification_report(y_test, y_pred, digits=4)

    # Binary metrics: Normal vs Fault
    y_test_binary = (y_test != "NORMAL")
    y_pred_binary = (y_pred != "NORMAL")

    cm = confusion_matrix(y_test_binary, y_pred_binary)
    tn, fp, fn, tp = cm.ravel()

    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = 2 * (precision * recall) / max(1e-9, precision + recall)
    fpr = fp / max(1, fp + tn)

    # Save artifact
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    joblib.dump(clf, output_path)
    logger.info("Model saved to %s", output_path)

    metadata = {
        "model_name": "lgbm_high_precision_weather_classifier",
        "version_tag": f"v3.2-physics-informed-25pct-train-75pct-test-n{len(X)}",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_source": "Jena Climate Dataset (420,551 real records from Kaggle/MPI)",
        "train_partition_pct": 25.0,
        "test_partition_pct": 75.0,
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "results_on_75pct_test": {
            "binary_precision": round(precision, 5),
            "binary_recall": round(recall, 5),
            "binary_f1": round(f1, 5),
            "false_positive_rate_pct": round(fpr * 100.0, 3),
            "weighted_multiclass_f1": round(f1_weighted, 5),
            "confusion_matrix": {"TP": int(tp), "FP": int(fp), "FN": int(fn), "TN": int(tn)},
            "meets_targets": {
                "precision_ge_97_5": bool(precision >= 0.975),
                "recall_ge_97_5": bool(recall >= 0.975),
                "fpr_lt_3_0": bool(fpr < 0.03),
            },
        },
        "feature_dim": X.shape[1],
        "artefact_path": output_path,
        "is_active": True,
    }

    json_path = os.path.join(os.path.dirname(output_path), "model_version.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print("\n" + "=" * 80)
    print("  ATMOSENSE AI — 25% TRAIN / 75% HELD-OUT TEST VERIFICATION REPORT")
    print("=" * 80)
    print(f"  Dataset Source           : Jena Climate (Kaggle / MPI) [420,551 Real Records]")
    print(f"  Training Split (25%)     : {len(X_train):,} samples")
    print(f"  Held-Out Test Split (75%): {len(X_test):,} samples")
    print("-" * 80)
    print("  MULTI-CLASS CLASSIFICATION REPORT (ON 75% HELD-OUT DATA):")
    print(report_str)
    print("-" * 80)
    print("  BINARY FAULT DETECTION RESULTS (ON 75% HELD-OUT TEST SPLIT):")
    print(f"    True Positives (TP)    : {tp:,}")
    print(f"    False Positives (FP)   : {fp:,}")
    print(f"    False Negatives (FN)   : {fn:,}")
    print(f"    True Negatives (TN)    : {tn:,}")
    print(f"    Precision              : {precision * 100:.3f}%  [Target: >= 97.5%]  -> {'[PASS]' if precision >= 0.975 else '[FAIL]'}")
    print(f"    Recall                 : {recall * 100:.3f}%  [Target: >= 97.5%]  -> {'[PASS]' if recall >= 0.975 else '[FAIL]'}")
    print(f"    F1 Score               : {f1 * 100:.3f}%")
    print(f"    False Positive Rate    : {fpr * 100:.4f}%  [Target: < 3.0%]   -> {'[PASS]' if fpr < 0.03 else '[FAIL]'}")
    print("=" * 80 + "\n")

    return metadata


def main():
    parser = argparse.ArgumentParser(description="Train on 25% and Test on 75% Held-Out Real Weather Dataset")
    parser.add_argument("--samples", type=int, default=420551, help="Total samples to load (default: all 420,551)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument(
        "--output",
        type=str,
        default=os.path.join(_BACKEND_ROOT, "models", "failure_mode_classifier.pkl"),
        help="Path for trained model pickle",
    )
    args = parser.parse_args()

    csv_path = os.path.join("data", "real", "jena_climate_2009_2016.csv")
    if not os.path.exists(csv_path):
        import urllib.request, zipfile
        os.makedirs("data/real", exist_ok=True)
        url = "https://storage.googleapis.com/tensorflow/tf-keras-datasets/jena_climate_2009_2016.csv.zip"
        urllib.request.urlretrieve(url, "data/real/jena_climate.zip")
        with zipfile.ZipFile("data/real/jena_climate.zip", "r") as z:
            z.extractall("data/real")

    raw_records = load_real_jena_raw(csv_path, max_records=args.samples)
    dataset = inject_physics_grounded_faults(raw_records, seed=args.seed)
    X, y = extract_high_precision_features(dataset)
    train_and_verify(X, y, args.output, seed=args.seed)


if __name__ == "__main__":
    main()
