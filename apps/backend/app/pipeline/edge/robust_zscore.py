"""Feature E: MAD robust z-score calculation."""
import numpy as np

def compute_robust_zscore(val: float, median: float, mad: float) -> float:
    if mad <= 0 or val is None:
        return 0.0
    return 0.6745 * (val - median) / mad
