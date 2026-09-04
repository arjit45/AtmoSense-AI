"""Feature F: Local rolling variance calculation."""
import numpy as np

def compute_rolling_variance(buffer: list) -> float:
    if len(buffer) < 2:
        return 0.0
    return float(np.var(buffer))
