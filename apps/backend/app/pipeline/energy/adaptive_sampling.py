"""Layer 8: Energy Efficiency - Adaptive Sampling Interval Recommendation.

Computes recommended sampling interval for AWS node to conserve battery during low
meteorological volatility or low battery states:
  - High Volatility or Low Battery (< 20%): Fast sampling (60s) for critical capture.
  - Normal Volatility & Normal Battery (> 50%): Standard sampling (180s).
  - Low Volatility & Stable State: Relaxed sampling (300s) to extend node battery life.
"""
from typing import Any, Dict


def recommend_adaptive_sampling_interval(
    battery_pct: float = 100.0,
    volatility_score: float = 0.0,
    is_fault: bool = False,
) -> Dict[str, Any]:
    """Computes recommended sampling interval in seconds and energy saving mode."""
    if is_fault or volatility_score > 0.7 or battery_pct < 15.0:
        # High priority telemetry mode
        recommended_interval_s = 60
        mode = "HIGH_BURST"
    elif battery_pct < 30.0:
        # Low power conservation mode
        recommended_interval_s = 300
        mode = "ECO_SAVER"
    elif volatility_score < 0.2:
        # Stable meteorology mode
        recommended_interval_s = 180
        mode = "BALANCED"
    else:
        recommended_interval_s = 60
        mode = "STANDARD"

    return {
        "recommended_interval_s": recommended_interval_s,
        "mode": mode,
        "battery_pct": float(battery_pct),
        "volatility_score": float(volatility_score),
    }
