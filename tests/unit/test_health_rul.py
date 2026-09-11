"""Unit tests for multi-metric health score and Weibull RUL estimation."""

import pytest
from app.pipeline.prognostics.health_score import compute_health_score
from app.pipeline.prognostics.rul_estimator import estimate_remaining_useful_life


def test_compute_health_score_healthy():
    """Verifies 100.0 score for nominal sensor performance."""
    score = compute_health_score(
        cusum_sp=0.0,
        cusum_sm=0.0,
        anomaly_burden=0.0,
        reconstruction_freq=0.0,
        spatial_residual=0.0,
        is_stuck_zero_variance=False,
        is_range_violated=False,
    )
    assert score == 100.0


def test_compute_health_score_stuck_sensor():
    """Verifies 50-point penalty for stuck zero-variance sensor."""
    score = compute_health_score(
        cusum_sp=0.0,
        cusum_sm=0.0,
        is_stuck_zero_variance=True,
    )
    assert score <= 50.0


def test_estimate_remaining_useful_life_weibull():
    """Verifies Weibull Remaining Useful Life estimation on a degrading trajectory."""
    # Degrade from 95 to 60 over 30 days
    timestamps = [float(i) for i in range(1, 31)]
    health_history = [95.0 - (i * 1.1) for i in range(30)]

    res = estimate_remaining_useful_life(
        health_history=health_history,
        timestamps_days=timestamps,
        critical_threshold=30.0,
    )

    assert "rul_days" in res
    assert res["model_type"] == "WEIBULL_HYBRID"
    assert res["status"] in ("WARNING", "MAINTENANCE_URGENT")
    assert res["rul_days"] > 0.0
