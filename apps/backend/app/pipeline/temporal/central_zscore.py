"""Long-window central robust z-score."""
import numpy as np

def compute_central_zscore(history: list, current_val: float) -> float:
    if not history or current_val is None:
        return 0.0
    med = float(np.median(history))
    mad = float(np.median(np.abs(np.array(history) - med)))
    if mad <= 0:
        return 0.0
    return 0.6745 * (current_val - med) / mad
