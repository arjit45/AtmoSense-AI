"""Unit tests for change-point detection module."""
import pytest
from app.pipeline.temporal.change_point import detect_change_point
from app.pipeline.temporal.temporal_qc import temporal_qc


def test_change_point_insufficient_samples():
    """Verify change point detection returns False for window < 6."""
    is_detected, mag = detect_change_point([20.0, 20.1, 20.0])
    assert not is_detected
    assert mag == 0.0


def test_change_point_stable_series():
    """Verify change point detection returns False for stable values."""
    window = [20.0, 20.1, 19.9, 20.0, 20.2, 20.0, 19.9, 20.1]
    is_detected, mag = detect_change_point(window, K=2.0)
    assert not is_detected


def test_change_point_step_shift_detected():
    """Verify change point detection identifies sudden step shift."""
    # First 5 readings at ~20.0, next 5 readings at ~30.0
    window = [20.0, 20.1, 19.9, 20.0, 20.2, 30.0, 30.1, 29.9, 30.0, 30.2]
    is_detected, mag = detect_change_point(window, K=1.5)
    assert is_detected
    assert mag > 5.0


@pytest.mark.asyncio
async def test_temporal_qc_change_point_integration():
    """Verify temporal_qc sets change_point_detected in evidence."""
    hist_t = [20.0, 20.0, 20.0, 30.0, 30.0]
    # Current observation is step shift at 30.0
    obs = {"temperature_c": 30.0, "pressure_hpa": 1013.25, "humidity_rh": 50.0}
    evidence = await temporal_qc(obs, history_t=hist_t)
    assert evidence.change_point_detected
    assert evidence.change_point_magnitude > 0.0
