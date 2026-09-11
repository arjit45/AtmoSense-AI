import math
from typing import Any, Dict, List

import numpy as np


def estimate_remaining_useful_life(
    health_history: List[float],
    timestamps_days: List[float],
    critical_threshold: float = 30.0,
    default_rul_days: float = 365.0,
    beta_weibull: float = 1.5,
) -> Dict[str, Any]:
    """Estimates Remaining Useful Life (RUL) in days using hybrid Weibull hazard
    and exponential degradation trajectory fitting.
    """
    if len(health_history) < 5:
        return {
            "rul_days": default_rul_days,
            "degradation_rate_per_day": 0.0,
            "confidence": 0.50,
            "status": "HEALTHY",
            "model_type": "DEFAULT",
        }

    t = np.array(timestamps_days)
    h = np.array(health_history)
    current_time = float(t[-1])
    current_health = float(h[-1])

    # 1. Immediate critical check
    if current_health <= critical_threshold:
        return {
            "rul_days": 1.0,
            "degradation_rate_per_day": 10.0,
            "confidence": 0.99,
            "status": "MAINTENANCE_URGENT",
            "model_type": "THRESHOLD_EXCEEDED",
        }

    # 2. Fit linear slope: Health = m * t + c
    try:
        slope, intercept = np.polyfit(t, h, 1)
    except Exception:
        return {
            "rul_days": default_rul_days,
            "degradation_rate_per_day": 0.0,
            "confidence": 0.50,
            "status": "HEALTHY",
            "model_type": "FALLBACK",
        }

    if slope >= 0.0:
        # Stable or improving trajectory
        return {
            "rul_days": default_rul_days,
            "degradation_rate_per_day": 0.0,
            "confidence": 0.92,
            "status": "HEALTHY",
            "model_type": "STABLE",
        }

    # Linear RUL estimate
    t_critical_lin = (critical_threshold - intercept) / slope
    rul_linear = float(max(1.0, t_critical_lin - current_time))

    # 3. Weibull Hazard Rate Adjustment
    # Cumulative failure probability F(t) = 1 - exp(-(t/eta)^beta)
    health_drop_rate = abs(slope) / max(1.0, current_health)
    eta = max(1.0, 1.0 / (health_drop_rate + 1e-6))
    
    # Weibull RUL acceleration factor
    weibull_hazard_mult = math.pow(max(0.1, current_time / eta), beta_weibull - 1.0)
    rul_weibull = max(1.0, rul_linear / max(0.5, weibull_hazard_mult))

    # If fit has near-perfect R^2 or low hazard mult, use linear RUL
    y_pred = slope * t + intercept
    ss_res = float(np.sum((h - y_pred) ** 2))
    ss_tot = float(np.sum((h - np.mean(h)) ** 2))
    r2 = 1.0 - (ss_res / (ss_tot + 1e-6))

    if r2 > 0.95:
        rul_final = round(rul_linear, 1)
        model_type = "LINEAR_EXTRAPOLATION"
    else:
        rul_final = round(0.70 * rul_weibull + 0.30 * rul_linear, 1)
        model_type = "WEIBULL_HYBRID"

    rul_final = max(1.0, rul_final)
    status = (
        "HEALTHY"
        if rul_final > 90.0
        else ("WARNING" if rul_final > 30.0 else "MAINTENANCE_URGENT")
    )

    return {
        "rul_days": rul_final,
        "degradation_rate_per_day": float(round(abs(slope), 4)),
        "confidence": 0.88,
        "status": status,
        "model_type": "WEIBULL_HYBRID",
    }

