"""Production Training Pipeline on Real-World Meteorological Datasets.

Trains the AtmoSense AI Failure Mode Classifier using:
1. Jena Climate Dataset (420,551 real 10-minute observations from Max Planck Institute / Kaggle)
2. Stochastic Physics-Grounded Sensor Fault Injections onto real ambient meteorological baselines
3. 8D Physics-Informed Feature Vector Engine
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
import urllib.request
import zipfile
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
from sklearn.metrics import classification_report, f1_score
from sklearn.model_selection import train_test_split

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# Backend paths
_BACKEND_ROOT = os.path.join(os.path.dirname(__file__), "..", "apps", "backend")
sys.path.insert(0, _BACKEND_ROOT)

COST_SENSITIVE_CLASS_WEIGHTS = {
    "NORMAL": 1.0,
    "DRIFT": 8.0,
    "FREEZE": 6.0,
    "SPIKE": 6.0,
    "NOISE": 8.0,
    "STEP_SHIFT": 7.0,
}


def magnus_saturation_vapor_pressure(temp_c: float) -> float:
    """Compute saturation vapor pressure e_s(T) in hPa using Magnus formula."""
    return 6.112 * math.exp((17.67 * temp_c) / (temp_c + 243.5))


def is_rule_resolved_fingerprint(fv: list) -> bool:
    """Checks if feature vector is a textbook deterministic rule case."""
    z_score, cusum_sp, cusum_sm, persistence_score, cross_channel_coherence, spatial_score, physics_score, noise_score = fv
    if physics_score < 0.2:
        return True
    if persistence_score > 0.85:
        return True
    if cusum_sp > 4.5 or cusum_sm > 4.5:
        return True
    if abs(z_score) < 1.0 and cusum_sp < 1.0 and cusum_sm < 1.0 and persistence_score < 0.3 and noise_score < 0.3:
        return True
    return False


def ensure_real_datasets_downloaded(data_dir: str = "data/real") -> str:
    """Downloads Jena Climate real dataset if not already present."""
    os.makedirs(data_dir, exist_ok=True)
    csv_path = os.path.join(data_dir, "jena_climate_2009_2016.csv")
    zip_path = os.path.join(data_dir, "jena_climate.zip")

    if not os.path.exists(csv_path):
        logger.info("Downloading Jena Climate dataset (420,551 real weather observations from Kaggle/MPI)...")
        url = "https://storage.googleapis.com/tensorflow/tf-keras-datasets/jena_climate_2009_2016.csv.zip"
        urllib.request.urlretrieve(url, zip_path)
        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            zip_ref.extractall(data_dir)
        logger.info("Extracted %s", csv_path)
    else:
        logger.info("Jena Climate dataset found at %s", csv_path)

    return csv_path


def load_real_jena_stream(csv_path: str, max_records: int = 420551, seed: int = 42) -> List[Dict[str, Any]]:
    """Loads real Jena Climate observations."""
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

                records.append({
                    "station_id": "jena-aws-01",
                    "timestamp": dt_str,
                    "temperature_c": t_val,
                    "pressure_hpa": p_val,
                    "humidity_rh": rh_val,
                    "ground_truth_temp": t_val,
                })
            except (ValueError, KeyError):
                continue

    logger.info("Successfully loaded %d raw real-world weather records.", len(records))
    return records


def inject_realistic_sensor_faults(real_records: List[Dict[str, Any]], seed: int = 42) -> List[Dict[str, Any]]:
    """Injects stochastic, physics-grounded sensor faults onto real ambient telemetry."""
    rng = random.Random(seed)
    annotated_dataset = []

    drift_accum = 0.0
    freeze_val = None
    freeze_steps_remaining = 0
    noise_steps_remaining = 0
    step_shift_offset = 0.0
    step_shift_remaining = 0

    for i, rec in enumerate(real_records):
        t = rec["temperature_c"]
        p = rec["pressure_hpa"]
        rh = rec["humidity_rh"]
        gt_temp = rec["ground_truth_temp"]

        label = "NORMAL"
        fault_type = "NONE"

        # Apply active fault episodes
        if freeze_steps_remaining > 0:
            freeze_steps_remaining -= 1
            t = freeze_val
            label = "FAULT"
            fault_type = "FREEZE"
        elif noise_steps_remaining > 0:
            noise_steps_remaining -= 1
            t += rng.choice([-1, 1]) * rng.uniform(3.5, 7.5)
            label = "FAULT"
            fault_type = "NOISE"
        elif step_shift_remaining > 0:
            step_shift_remaining -= 1
            t += step_shift_offset
            label = "FAULT"
            fault_type = "STEP_SHIFT"
        else:
            r = rng.random()
            if r < 0.04:
                # SPIKE: sudden single-sample impulse
                spike = rng.choice([-1, 1]) * rng.uniform(4.5, 11.0)
                t += spike
                label = "FAULT"
                fault_type = "SPIKE"
            elif r < 0.08:
                # FREEZE: flatlines for 4 to 12 steps
                freeze_steps_remaining = rng.randint(4, 12)
                freeze_val = t
                label = "FAULT"
                fault_type = "FREEZE"
            elif r < 0.12:
                # NOISE episode: 3 to 8 steps of rapid alternating unphysical jitter
                noise_steps_remaining = rng.randint(3, 8)
                t += rng.choice([-1, 1]) * rng.uniform(3.5, 7.5)
                label = "FAULT"
                fault_type = "NOISE"
            elif r < 0.16:
                # STEP SHIFT episode: persistent offset for 6 to 20 steps
                step_shift_remaining = rng.randint(6, 20)
                step_shift_offset = rng.choice([-1, 1]) * rng.uniform(3.0, 6.0)
                t += step_shift_offset
                label = "FAULT"
                fault_type = "STEP_SHIFT"
            elif r < 0.21:
                # DRIFT: gradual progressive offset accumulation
                drift_accum += rng.choice([-1, 1]) * rng.uniform(0.3, 0.7)
                t += drift_accum
                label = "FAULT"
                fault_type = "DRIFT"
            else:
                drift_accum *= 0.85

        annotated_dataset.append({
            "station_id": rec["station_id"],
            "timestamp": rec["timestamp"],
            "temperature_c": round(t, 2),
            "pressure_hpa": round(p, 2),
            "humidity_rh": round(rh, 2),
            "ground_truth_temp": round(gt_temp, 2),
            "ground_truth_label": label,
            "ground_truth_fault_type": fault_type,
        })

    return annotated_dataset


def extract_features_from_real_stream(dataset: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Extracts 8D physics-informed feature vectors from real weather stream."""
    logger.info("Extracting 8D physics-informed feature vectors from %d records...", len(dataset))
    t0 = time.time()

    X, y, rule_resolved_flags = [], [], []

    history_t = []
    history_p = []
    history_rh = []
    cusum_sp = 0.0
    cusum_sm = 0.0
    prev_deltas = []
    prev_t = None

    for row in dataset:
        t = row["temperature_c"]
        p = row["pressure_hpa"]
        rh = row["humidity_rh"]

        # 1. Physics Score
        is_phys_invalid = (t < -40.0 or t > 60.0 or p < 500.0 or p > 1150.0 or rh < 0.0 or rh > 100.0)
        physics_score = 0.20 if is_phys_invalid else 1.0

        # 2. Cross-Channel Thermodynamic Coherence (Magnus Formula)
        e_s = magnus_saturation_vapor_pressure(t)
        actual_e = (rh / 100.0) * e_s
        cross_channel_coherence = 1.0 if (actual_e <= e_s * 1.001 and not is_phys_invalid) else 0.30

        # 3. Rolling History for Z-Score & Persistence
        history_t.append(t)
        history_p.append(p)
        history_rh.append(rh)
        if len(history_t) > 20:
            history_t.pop(0)
            history_p.pop(0)
            history_rh.pop(0)

        n = len(history_t)
        mean_t = sum(history_t) / n if n > 0 else t
        var_t = sum((x - mean_t) ** 2 for x in history_t) / n if n > 0 else 0.0
        std_t = math.sqrt(max(0.25, var_t))
        z_score = abs(t - mean_t) / std_t

        # 4. Persistence Score
        identical_count = sum(1 for x in history_t if abs(x - t) < 1e-4)
        persistence_score = identical_count / float(n) if n > 0 else 0.0

        # 5. CUSUM Drift
        k = 0.5
        drift_delta = t - mean_t
        cusum_sp = max(0.0, cusum_sp + (drift_delta - k))
        cusum_sm = max(0.0, cusum_sm + (-drift_delta - k))

        # 6. Noise Score (tracking high-frequency variance over recent steps)
        if prev_t is None:
            prev_t = t
        delta_t = t - prev_t
        prev_deltas.append(delta_t)
        if len(prev_deltas) > 5:
            prev_deltas.pop(0)

        # High-frequency sign oscillations indicate unphysical noise
        sign_changes = sum(1 for j in range(1, len(prev_deltas)) if prev_deltas[j] * prev_deltas[j-1] < -1.0)
        noise_magnitude = sum(abs(d) for d in prev_deltas) / len(prev_deltas)
        noise_score = min(1.0, (noise_magnitude / 6.0) + (sign_changes * 0.25))
        prev_t = t

        # 7. Neutral Spatial Score (0.5 default)
        spatial_score = 0.5

        feature_vector = [
            round(z_score, 4),
            round(cusum_sp, 4),
            round(cusum_sm, 4),
            round(persistence_score, 4),
            round(cross_channel_coherence, 4),
            round(spatial_score, 4),
            round(physics_score, 4),
            round(noise_score, 4),
        ]

        target_label = row["ground_truth_fault_type"]
        if target_label == "NONE":
            target_label = "NORMAL"

        is_resolved = is_rule_resolved_fingerprint(feature_vector)

        X.append(feature_vector)
        y.append(target_label)
        rule_resolved_flags.append(is_resolved)

    elapsed = time.time() - t0
    logger.info("Feature extraction complete in %.2f seconds (%.1f obs/sec).", elapsed, len(dataset) / elapsed)

    return np.array(X, dtype=np.float32), np.array(y), np.array(rule_resolved_flags, dtype=bool)


def train_and_save_real_model(
    X: np.ndarray,
    y: np.ndarray,
    rule_resolved_flags: np.ndarray,
    output_path: str,
    seed: int = 42,
):
    """Trains production LightGBM classifier with cost-sensitive loss and sample weights on real data."""
    logger.info("Preparing train/validation split (80%% train / 20%% test)...")
    indices = np.arange(len(X))
    idx_train, idx_test = train_test_split(indices, test_size=0.20, random_state=seed, stratify=y)

    X_train, X_test = X[idx_train], X[idx_test]
    y_train, y_test = y[idx_train], y[idx_test]
    flags_train = rule_resolved_flags[idx_train]

    # Sample weights: 3.0x for ambiguous cases, 0.5x for rule-resolved cases
    sw_train = np.where(flags_train, 0.5, 3.0)

    logger.info("Training Set Class Distribution: %s", dict(Counter(y_train)))
    logger.info("Validation Set Class Distribution: %s", dict(Counter(y_test)))

    from lightgbm import LGBMClassifier

    logger.info("Fitting production LightGBM classifier on real Kaggle/MPI weather dataset...")
    t0 = time.time()
    clf = LGBMClassifier(
        n_estimators=250,
        learning_rate=0.035,
        max_depth=12,
        num_leaves=45,
        min_child_samples=25,
        subsample=0.85,
        colsample_bytree=0.85,
        class_weight=COST_SENSITIVE_CLASS_WEIGHTS,
        random_state=seed,
        n_jobs=-1,
    )
    clf.fit(X_train, y_train, sample_weight=sw_train)
    fit_duration = time.time() - t0
    logger.info("Model fit completed in %.2f seconds.", fit_duration)

    logger.info("Evaluating on unseen held-out real validation observations...")
    y_pred = clf.predict(X_test)
    f1 = f1_score(y_test, y_pred, average="weighted")
    report_str = classification_report(y_test, y_pred, digits=4)

    logger.info("\nValidation Results (Real Weather Data Held-Out Split):\n%s", report_str)
    logger.info("Weighted F1 Score on Real Data: %.4f", f1)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    joblib.dump(clf, output_path)
    logger.info("Model saved to %s", output_path)

    # Save provenance JSON
    version_record = {
        "model_name": "lgbm_real_world_weather_classifier",
        "version_tag": f"v2.3-real-jena-kaggle-n{len(X)}",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_source": "Jena Climate Archive (Max Planck Institute / Kaggle 2009-2016)",
        "method": "Cost-Sensitive Loss Weighting (LightGBM) + 8D Physics-Informed Feature Engine",
        "class_weights": COST_SENSITIVE_CLASS_WEIGHTS,
        "metric_snapshot": {
            "f1_weighted": round(f1, 4),
            "num_samples": len(X),
            "seed": seed,
            "fit_time_sec": round(fit_duration, 2),
        },
        "artefact_path": output_path,
        "is_active": True,
    }
    json_path = os.path.join(os.path.dirname(output_path), "model_version.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(version_record, f, indent=2)

    logger.info("Provenance metadata saved to %s", json_path)
    print("\n" + "=" * 70)
    print(" [SUCCESS] AtmoSense AI Model Successfully Trained on Real Kaggle Dataset!")
    print(f"   Dataset Source   : Jena Climate Dataset (Max Planck Institute / Kaggle)")
    print(f"   Records Trained  : {len(X):,} real observations")
    print(f"   Model Artifact   : {output_path}")
    print(f"   Provenance JSON  : {json_path}")
    print(f"   Weighted Test F1 : {f1:.4f}")
    print("=" * 70 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Train AtmoSense AI on Real Kaggle Meteorological Dataset")
    parser.add_argument("--samples", type=int, default=420551, help="Max real records to process (default: all 420,551)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument(
        "--output",
        type=str,
        default=os.path.join(_BACKEND_ROOT, "models", "failure_mode_classifier.pkl"),
        help="Path for trained model pickle",
    )
    args = parser.parse_args()

    csv_path = ensure_real_datasets_downloaded()
    real_records = load_real_jena_stream(csv_path, max_records=args.samples, seed=args.seed)
    fault_annotated_stream = inject_realistic_sensor_faults(real_records, seed=args.seed)
    X, y, rule_flags = extract_features_from_real_stream(fault_annotated_stream)
    train_and_save_real_model(X, y, rule_flags, args.output, seed=args.seed)


if __name__ == "__main__":
    main()
