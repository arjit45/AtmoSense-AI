"""Feature F: Local rolling variance calculation."""
from typing import List

import numpy as np


def compute_rolling_variance(buffer: List[float]) -> float:
    if len(buffer) < 2:
        return 0.0
    return float(np.var(buffer))
