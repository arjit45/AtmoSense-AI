#!/usr/bin/env python
"""Train the AtmoSense AI failure-mode RandomForest classifier.

Usage:
    python scripts/train_ml_classifier.py [--samples N] [--csv PATH] [--seed S]

Dataset source (pluggable):
    Default  : generates N synthetic labeled observations in-process.
    --csv    : reads a frozen labeled CSV/Parquet export instead.
               CSV must have columns matching the feature vector names below
               plus a 'label' column with values:
               SPIKE | FREEZE | DRIFT | NOISE | NORMAL

Feature vector (must match ml_classifier.py):
    z_score, cusum_sp, cusum_sm, persistence_score,
    cross_channel_coherence, spatial_score, physics_score, noise_score (or behaviour_score)

Model output:
    apps/backend/models/failure_mode_classifier.pkl  (joblib)
    apps/backend/models/model_version.json            (provenance metadata)
"""
import argparse
import asyncio
import json
import logging
import os
import sys
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

# ── Make the backend app importable ───────────────────────────────────────────
_BACKEND_ROOT = os.path.join(os.path.dirname(__file__), "..", "apps", "backend")
sys.path.insert(0, _BACKEND_ROOT)

os.environ.setdefault("ENV", "testing")
os.environ.setdefault("JWT_SECRET_KEY", "train_script_not_for_auth_x1y2z3w4a5b6c7d8")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///demo.db")

from app.benchmark.dataset_generator import generate_synthetic_benchmark_stream


# ── Feature extraction via Real Pipeline QC Layers ─────────────────────────────

async def _extract_features_from_synthetic_async(stream):
    """Convert the synthetic dataset into (X, y) training arrays using real QC engine calculations."""
    from app.pipeline.physics.physics_qc import physics_qc
    from app.pipeline.temporal.temporal_qc import temporal_qc
    from app.pipeline.orchestrator import behaviour_qc

    X, y = [], []
    history_t, history_p, history_rh = [], [], []
    cusum_state = {"s_plus": 0.0, "s_minus": 0.0}
    prev_obs = None

    for item in stream:
        label = item["ground_truth_fault_type"]
        class_label = label if label != "NONE" else "NORMAL"

        t = item["temperature_c"]
        p = item["pressure_hpa"]
        rh = item["humidity_rh"]

        # Run actual pipeline engines
        physics_ev = await physics_qc(item, prev_obs)
        temporal_ev = await temporal_qc(item, history_t, history_p, history_rh, cusum_state)
        behaviour_ev = await behaviour_qc(item)

        # Update CUSUM state for next iteration
        cusum_state["s_plus"] = temporal_ev.cusum_sp
        cusum_state["s_minus"] = temporal_ev.cusum_sm

        # Spatial score: single station benchmark stream -> 0.5 (neutral)
        spatial_score = 0.5

        feature_vector = [
            temporal_ev.z_score,
            temporal_ev.cusum_sp,
            temporal_ev.cusum_sm,
            temporal_ev.persistence_score,
            temporal_ev.cross_channel_coherence,
            spatial_score,
            physics_ev.physics_score,
            behaviour_ev.noise_score,
        ]

        X.append(feature_vector)
        y.append(class_label)

        # Append to rolling history window (up to 20 samples)
        history_t.append(t)
        history_p.append(p)
        history_rh.append(rh)
        if len(history_t) > 20:
            history_t.pop(0)
            history_p.pop(0)
            history_rh.pop(0)

        prev_obs = item

    return X, y


def _load_csv_dataset(csv_path: str):
    """Load a frozen labeled CSV/Parquet dataset with column alias harmonization."""
    import pandas as pd
    if csv_path.endswith(".parquet"):
        df = pd.read_parquet(csv_path)
    else:
        df = pd.read_csv(csv_path)

    # Harmonize noise_score vs behaviour_score column names
    if "noise_score" in df.columns and "behaviour_score" not in df.columns:
        df["behaviour_score"] = df["noise_score"]
    elif "behaviour_score" in df.columns and "noise_score" not in df.columns:
        df["noise_score"] = df["behaviour_score"]

    feature_cols = [
        "z_score", "cusum_sp", "cusum_sm", "persistence_score",
        "cross_channel_coherence", "spatial_score", "physics_score", "noise_score",
    ]
    missing = [c for c in feature_cols if c not in df.columns]
    if missing:
        raise ValueError(f"CSV missing required columns: {missing}")
    if "label" not in df.columns:
        raise ValueError("CSV must have a 'label' column.")

    X = df[feature_cols].values.tolist()
    y = df["label"].tolist()
    return X, y


# ── Training ──────────────────────────────────────────────────────────────────

def train(X, y, seed: int = 42):
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import classification_report, f1_score

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=seed, stratify=y
    )

    clf = RandomForestClassifier(
        n_estimators=100,
        max_depth=8,
        min_samples_leaf=2,
        random_state=seed,
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    report = classification_report(y_test, y_pred, output_dict=True)
    f1 = f1_score(y_test, y_pred, average="weighted")

    logger.info("Classification report:\n%s", classification_report(y_test, y_pred))
    logger.info("Weighted F1: %.4f", f1)

    return clf, report, f1


def save_model(clf, output_path: str):
    import joblib
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    joblib.dump(clf, output_path)
    logger.info("Model saved → %s", output_path)


def main():
    parser = argparse.ArgumentParser(description="Train AtmoSense AI failure-mode classifier")
    parser.add_argument("--samples", type=int, default=100000,
                        help="Synthetic samples to generate (default: 100000)")
    parser.add_argument("--csv", type=str, default=None,
                        help="Path to frozen labeled CSV/Parquet dataset (overrides --samples)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--output", type=str,
                        default=os.path.join(
                            os.path.dirname(__file__), "..",
                            "apps", "backend", "models", "failure_mode_classifier.pkl"
                        ),
                        help="Output path for the serialized model")
    args = parser.parse_args()

    # ── Dataset ───────────────────────────────────────────────────────────────
    if args.csv:
        logger.info("Loading labeled dataset from CSV: %s", args.csv)
        X, y = _load_csv_dataset(args.csv)
    else:
        logger.info("Generating %d synthetic samples (seed=%d)...", args.samples, args.seed)
        stream = generate_synthetic_benchmark_stream(num_samples=args.samples, seed=args.seed)
        X, y = asyncio.run(_extract_features_from_synthetic_async(stream))

    from collections import Counter
    logger.info("Class distribution: %s", dict(Counter(y)))

    # ── Train ─────────────────────────────────────────────────────────────────
    clf, report, f1 = train(X, y, seed=args.seed)

    # ── Save model ────────────────────────────────────────────────────────────
    output_path = os.path.abspath(args.output)
    save_model(clf, output_path)

    # ── Model version record (persist metadata to model_version.json) ─────────
    version_record = {
        "model_name": "rf_classifier",
        "version_tag": f"v1.0-synthetic-n{len(X)}",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "data_status_filter": "VALID",
        "metric_snapshot": {
            "f1_weighted": round(f1, 4),
            "num_samples": len(X),
            "seed": args.seed,
        },
        "artefact_path": output_path,
        "is_active": True,
    }
    json_path = os.path.join(os.path.dirname(output_path), "model_version.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(version_record, f, indent=2)

    logger.info("Model version JSON saved → %s", json_path)
    print(f"\n[DONE] Training complete -- model at: {output_path}")
    print(f"   Model Version JSON: {json_path}")
    print(f"   Weighted F1: {f1:.4f}")


if __name__ == "__main__":
    main()
