"""RandomForest failure-mode classifier — inference wrapper.

Loads the serialized RandomForest model from settings.MODEL_ARTEFACT_PATH
at first call (lazy-loaded, cached in module scope).

Feature vector layout (must match train_ml_classifier.py):
  [z_score, cusum_sp, cusum_sm, persistence_score,
   cross_channel_coherence, spatial_score, physics_score, behaviour_score]

Returns one of: "SPIKE" | "FREEZE" | "DRIFT" | "NOISE" | "STEP_SHIFT" | "NORMAL" | "UNKNOWN"

Graceful degradation:
  If the model file is not found (e.g. before first training run), logs a
  one-time WARNING and returns "UNKNOWN". The pipeline continues; the
  fingerprint rule-based fallback provides the root-cause signal.
"""
import logging
import os
from typing import Any, List

logger = logging.getLogger(__name__)

_MODEL = None          # Cached joblib model (loaded once)
_LOAD_ATTEMPTED = False
_LABELS = ["SPIKE", "FREEZE", "DRIFT", "NOISE", "STEP_SHIFT", "NORMAL"]


def warm_up() -> None:
    """Eagerly load the ML model (and its sklearn/joblib dependency chain).

    Call at application startup so the multi-second first-import cost is paid
    during boot, not inside the first observation's latency budget.
    """
    _load_model()


def _load_model() -> Any:
    """Lazy-load the serialized classifier. Logs warning if unavailable."""
    global _MODEL, _LOAD_ATTEMPTED
    if _LOAD_ATTEMPTED:
        return _MODEL
    _LOAD_ATTEMPTED = True

    try:
        import joblib

        from app.config import settings

        path = settings.MODEL_ARTEFACT_PATH
        if not os.path.isfile(path):
            if path in ("apps/backend/models/failure_mode_classifier.pkl", "models/failure_mode_classifier.pkl"):
                alt_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "models", "failure_mode_classifier.pkl"))
                if os.path.isfile(alt_path):
                    path = alt_path

            if not os.path.isfile(path):
                logger.warning(
                    "ML classifier model file not found at '%s'. "
                    "Run scripts/train_ml_classifier.py to generate it. "
                    "Returning 'UNKNOWN' until model is available.",
                    path,
                )
                return None
        _MODEL = joblib.load(path)
        logger.info("ML failure-mode classifier loaded from '%s'.", path)
    except Exception as exc:
        logger.warning("Failed to load ML classifier: %s. Returning 'UNKNOWN'.", exc)
        _MODEL = None

    return _MODEL


def classify_failure_mode(feature_vector: List[float]) -> str:
    """Classify a sensor failure mode from the 8-element feature vector.

    Args:
        feature_vector: [z_score, cusum_sp, cusum_sm, persistence_score,
                         cross_channel_coherence, spatial_score,
                         physics_score, behaviour_score]

    Returns:
        One of "SPIKE", "FREEZE", "DRIFT", "NOISE", "STEP_SHIFT", "NORMAL", "UNKNOWN".
    """
    model = _load_model()
    if model is None:
        return "UNKNOWN"

    try:
        import numpy as np
        features_np = np.array(feature_vector, dtype=float).reshape(1, -1)
        pred = model.predict(features_np)[0]
        return str(pred)
    except Exception as e:
        logger.error(f"ML classifier inference failed: {e}. Feature types: {[type(x) for x in feature_vector]}. Returning 'UNKNOWN'.")
        return "UNKNOWN"
