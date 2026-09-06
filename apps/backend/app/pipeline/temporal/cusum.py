"""CUSUM S+/S- single primary drift and change-point detector."""
from typing import Dict, Tuple


def update_cusum(
    val: float,
    mean: float,
    std: float,
    s_plus: float = 0.0,
    s_minus: float = 0.0,
    k: float = 0.5,
    h: float = 5.0
) -> Tuple[float, float, bool]:
    """Updates CUSUM S+ and S- statistics and checks decision threshold h.
    Returns (s_plus_next, s_minus_next, drift_triggered).
    """
    if std <= 1e-6 or val is None or mean is None:
        return s_plus, s_minus, False

    z = (val - mean) / std
    s_plus_next = max(0.0, float(s_plus + z - k))
    s_minus_next = max(0.0, float(s_minus - z - k))
    triggered = (s_plus_next > h) or (s_minus_next > h)

    return s_plus_next, s_minus_next, triggered

def reset_cusum() -> Dict[str, float]:
    """Resets CUSUM state counters after calibration or maintenance."""
    return {"s_plus": 0.0, "s_minus": 0.0}
