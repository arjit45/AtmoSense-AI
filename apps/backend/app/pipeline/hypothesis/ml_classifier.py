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
    """Classify a sensor failure mode from the feature vector.

    Args:
        feature_vector: [z_score, cusum_sp, cusum_sm, persistence_score,
                         cross_channel_coherence, spatial_score,
                         physics_score, behaviour_score, ...]

    Returns:
        One of "SPIKE", "FREEZE", "DRIFT", "NOISE", "STEP_SHIFT", "NORMAL", "UNKNOWN".
    """
    model = _load_model()
    if model is None:
        return "UNKNOWN"

    try:
        import numpy as np
        features_np = np.array(feature_vector, dtype=float).reshape(1, -1)
        n_expected = getattr(model, "n_features_in_", None)
        if not isinstance(n_expected, int):
            n_expected = features_np.shape[1]

        if features_np.shape[1] < n_expected:
            fv = list(features_np[0])
            z = fv[0] if len(fv) > 0 else 0.0
            sp = fv[1] if len(fv) > 1 else 0.0
            sm = fv[2] if len(fv) > 2 else 0.0
            pers = fv[3] if len(fv) > 3 else 0.0
            coh = fv[4] if len(fv) > 4 else 1.0
            ns = fv[7] if len(fv) > 7 else 0.0

            thermo_res = max(0.0, (1.0 - coh) * 5.0)
            freeze_log = -6.0 if pers > 0.7 else -0.5
            cusum_stat = sp + sm
            sign_flips = 3.0 if ns > 0.5 else 0.0
            mean_abs_delta = ns * 4.0
            delta_t = ns * 5.0
            impulse_acc = abs(z) * 1.5

            ext = [thermo_res, freeze_log, cusum_stat, sign_flips, mean_abs_delta, delta_t, impulse_acc]
            full_fv = fv + ext[:n_expected - len(fv)]
            features_np = np.array(full_fv, dtype=float).reshape(1, -1)
        elif features_np.shape[1] > n_expected:
            features_np = features_np[:, :n_expected]

        pred = model.predict(features_np)[0]
        return str(pred)
    except Exception as e:
        logger.error(f"ML classifier inference failed: {e}. Feature types: {[type(x) for x in feature_vector]}. Returning 'UNKNOWN'.")
        return "UNKNOWN"

