"""Tier 3 Self-Healing Engine: Diurnal Climatological Baseline Imputation.

Fallback imputation mechanism using historical diurnal means when spatial and short-term
temporal predictors are unavailable.
"""
import math
from datetime import datetime
from typing import Optional, Tuple

# Standard tropical/subtropical baseline defaults
DEFAULT_CLIMATOLOGY = {
    "temperature_c": 24.0,
    "pressure_hpa": 1013.25,
    "humidity_rh": 65.0,
}


def reconstruct_tier3_climatology(
    target_var: str, timestamp: Optional[datetime] = None
) -> Tuple[float, float]:
    """Returns diurnal climatological baseline estimate.

    Returns:
        Tuple[reconstructed_val, tier_confidence]: (imputed_value, confidence=0.50)
    """
    baseline_val = DEFAULT_CLIMATOLOGY.get(target_var, 20.0)

    # Slight diurnal temperature cycle adjustment if timestamp available
    if target_var == "temperature_c" and timestamp:
        hour = timestamp.hour
        # Diurnal temp wave peak at 14:00 (+3°C), trough at 04:00 (-3°C)
        diurnal_offset = 3.0 * math.sin((hour - 8) * math.pi / 12.0)
        baseline_val += diurnal_offset

    return float(baseline_val), 0.50
