"""Layer 9: Sensor Prognostics - Remaining Useful Life (RUL) Estimation.

Fits linear degradation slope on historical health score trajectories to predict
estimated days remaining before health score drops below critical threshold (H < 30.0).
"""

from typing import Any, Dict, List

import numpy as np


def estimate_remaining_useful_life(
    health_history: List[float],
    timestamps_days: List[float],
    critical_threshold: float = 30.0,
    default_rul_days: float = 365.0,
) -> Dict[str, Any]:
    """Estimates Remaining Useful Life (RUL) in days based on linear trend fitting."""
    if len(health_history) < 5:
        return {
            "rul_days": default_rul_days,
            "degradation_rate_per_day": 0.0,
            "confidence": 0.50,
            "status": "HEALTHY",
        }

    # Fit linear slope: Health = m * t + c
    t = np.array(timestamps_days)
    h = np.array(health_history)

    try:
        slope, intercept = np.polyfit(t, h, 1)
    except Exception:
        return {
            "rul_days": default_rul_days,
            "degradation_rate_per_day": 0.0,
            "confidence": 0.50,
            "status": "HEALTHY",
        }

    current_time = t[-1]

    if slope >= 0.0:
        # Stable or improving trajectory
        return {
            "rul_days": default_rul_days,
            "degradation_rate_per_day": 0.0,
            "confidence": 0.90,
            "status": "HEALTHY",
        }

    # Solve for t_critical: critical_threshold = slope * t_critical + intercept
    t_critical = (critical_threshold - intercept) / slope
    rul_days = float(max(1.0, t_critical - current_time))

    status = (
        "HEALTHY" if rul_days > 90.0 else ("WARNING" if rul_days > 30.0 else "MAINTENANCE_URGENT")
    )

    return {
        "rul_days": round(rul_days, 1),
        "degradation_rate_per_day": float(abs(slope)),
        "confidence": 0.85,
        "status": status,
    }
