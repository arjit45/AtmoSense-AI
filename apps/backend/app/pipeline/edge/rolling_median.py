"""Feature D: Rolling median residual calculation."""
from typing import List

import numpy as np


def compute_rolling_median_residual(buffer: List[float], current_val: float) -> float:
    if not buffer or current_val is None:
        return 0.0
    return abs(current_val - float(np.median(buffer)))
