"""Unit tests for the ML classifier and fingerprint modules.

Tests verify:
  1. classify_failure_mode() returns UNKNOWN gracefully when model is absent.
  2. After training runs, inference returns a valid label.
  3. match_fingerprint() returns correct results for all 4 fault types.
"""
import pytest
from unittest.mock import patch, MagicMock


# ── Fingerprint rule-based tests (no model needed) ─────────────────────────

from app.pipeline.hypothesis.fingerprints import match_fingerprint


def test_fingerprint_freeze():
    ev = {"persistence_score": 0.95, "cusum_sp": 0.0, "cusum_sm": 0.0,
          "z_score": 0.1, "noise_score": 0.0}
    assert match_fingerprint(ev) == "FREEZE"


def test_fingerprint_drift_cusum_sp():
    ev = {"persistence_score": 0.1, "cusum_sp": 7.0, "cusum_sm": 0.0,
          "z_score": 0.5, "noise_score": 0.0}
    assert match_fingerprint(ev) == "DRIFT"


def test_fingerprint_drift_cusum_sm():
    ev = {"persistence_score": 0.1, "cusum_sp": 0.0, "cusum_sm": 6.0,
          "z_score": 0.5, "noise_score": 0.0}
    assert match_fingerprint(ev) == "DRIFT"


def test_fingerprint_spike():
    ev = {"persistence_score": 0.1, "cusum_sp": 1.0, "cusum_sm": 0.0,
          "z_score": 5.5, "noise_score": 0.0}
    assert match_fingerprint(ev) == "SPIKE"


def test_fingerprint_noise():
    ev = {"persistence_score": 0.1, "cusum_sp": 0.5, "cusum_sm": 0.0,
          "z_score": 1.0, "noise_score": 0.85}
    assert match_fingerprint(ev) == "NOISE"


def test_fingerprint_unknown_no_signal():
    ev = {"persistence_score": 0.0, "cusum_sp": 0.0, "cusum_sm": 0.0,
          "z_score": 0.0, "noise_score": 0.0}
    assert match_fingerprint(ev) == "UNKNOWN"


# ── ML classifier: graceful degradation when model is absent ───────────────

def test_classify_failure_mode_model_absent(tmp_path, monkeypatch):
    """When model file is missing, classify_failure_mode must return UNKNOWN."""
    import app.pipeline.hypothesis.ml_classifier as clf_module

    # Force reset of cached state for isolation
    clf_module._MODEL = None
    clf_module._LOAD_ATTEMPTED = False

    monkeypatch.setattr("app.config.settings.MODEL_ARTEFACT_PATH",
                        str(tmp_path / "nonexistent.pkl"))

    result = clf_module.classify_failure_mode([1.0, 0.0, 0.0, 0.1, 0.9, 0.5, 1.0, 0.05])
    assert result == "UNKNOWN"

    # Reset for other tests
    clf_module._MODEL = None
    clf_module._LOAD_ATTEMPTED = False


# ── ML classifier: inference with a mocked loaded model ────────────────────

def test_classify_failure_mode_with_model(monkeypatch):
    """When a model is loaded, classify_failure_mode returns its prediction."""
    import app.pipeline.hypothesis.ml_classifier as clf_module

    mock_clf = MagicMock()
    mock_clf.predict.return_value = ["SPIKE"]

    clf_module._MODEL = mock_clf
    clf_module._LOAD_ATTEMPTED = True

    result = clf_module.classify_failure_mode([5.0, 0.0, 0.0, 0.05, 0.3, 0.5, 1.0, 0.5])
    assert result == "SPIKE"
    mock_clf.predict.assert_called_once()

    # Cleanup
    clf_module._MODEL = None
    clf_module._LOAD_ATTEMPTED = False


# ── Valid return labels ────────────────────────────────────────────────────

VALID_LABELS = {"SPIKE", "FREEZE", "DRIFT", "NOISE", "NORMAL", "UNKNOWN"}


def test_classify_returns_valid_label():
    """classify_failure_mode must always return a known string."""
    import app.pipeline.hypothesis.ml_classifier as clf_module
    clf_module._MODEL = None
    clf_module._LOAD_ATTEMPTED = False

    with patch("os.path.isfile", return_value=False):
        result = clf_module.classify_failure_mode([0.0] * 8)
    assert result in VALID_LABELS

    clf_module._MODEL = None
    clf_module._LOAD_ATTEMPTED = False
