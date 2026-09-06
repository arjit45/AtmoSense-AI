"""Change-Point Detection module for temporal Quality Control.

Detects sudden level shifts in time-series measurements by comparing
the mean of the recent window half against the previous window half,
scaled by the full window's standard deviation.
"""
from typing import Sequence, Tuple

import numpy as np


def detect_change_point(window: Sequence[float], K: float = 1.5) -> Tuple[bool, float]:
    """Detects if a step-change / level shift occurred in the given window.

    Args:
        window: Sequence of float observation values ordered chronologically.
        K: Multiplier threshold for change detection (default 1.5).

    Returns:
        Tuple[bool, float]: (is_change_point_detected, shift_magnitude)
    """
    clean_vals = [float(v) for v in window if v is not None and not np.isnan(v)]
    if len(clean_vals) < 6:
        return False, 0.0

    n = len(clean_vals)
    half = n // 2
    former = clean_vals[:half]
    latter = clean_vals[half:]

    mean_former = float(np.mean(former))
    mean_latter = float(np.mean(latter))
    std_baseline = float(np.std(former, ddof=1)) if len(former) > 1 else 0.0

    shift_mag = abs(mean_latter - mean_former)

    if std_baseline > 1e-6:
        is_detected = bool(shift_mag > max(1.0, K * std_baseline))
    else:
        is_detected = bool(shift_mag > 1.0)

    return is_detected, round(shift_mag, 4)
