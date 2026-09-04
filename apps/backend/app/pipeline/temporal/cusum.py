"""CUSUM S+/S- single primary drift/change-point detector."""
from typing import Tuple

def update_cusum(val: float, mean: float, std: float, s_plus: float, s_minus: float, k: float = 0.5, h: float = 5.0) -> Tuple[float, float, bool]:
    """Updates CUSUM S+ and S- statistics and checks decision threshold h."""
    if std <= 0 or val is None:
        return s_plus, s_minus, False
    z = (val - mean) / std
    s_plus_next = max(0.0, s_plus + z - k)
    s_minus_next = max(0.0, s_minus - z - k)
    triggered = (s_plus_next > h) or (s_minus_next > h)
    return s_plus_next, s_minus_next, triggered
