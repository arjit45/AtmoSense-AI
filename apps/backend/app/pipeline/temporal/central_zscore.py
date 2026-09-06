"""Long-window central robust z-score calculation using Median Absolute Deviation (MAD)."""
from typing import List, Optional

import numpy as np


def compute_central_zscore(history: List[float], current_val: Optional[float]) -> float:
    """Computes robust z-score using MAD with standard normal scaling factor 1.4826."""
    if not history or current_val is None:
        return 0.0

    clean_history = [float(v) for v in history if v is not None]
    if not clean_history:
        return 0.0

    med = float(np.median(clean_history))
    mad = float(np.median(np.abs(np.array(clean_history) - med)))

    if mad <= 1e-6:
        return 0.0 if abs(current_val - med) <= 1e-6 else 10.0

    # Standard normal MAD scale factor = 1.4826
    normal_scaled_mad = 1.4826 * mad
    return float((current_val - med) / normal_scaled_mad)
