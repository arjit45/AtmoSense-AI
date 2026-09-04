"""Layer 2: Magnus/Tetens thermodynamic computations for saturation vapor pressure, vapor pressure, and mixing ratio."""
import numpy as np

def saturation_vapor_pressure_es(temp_c: float) -> float:
    """Magnus/Tetens formula for saturation vapor pressure es(T) in hPa."""
    if temp_c is None:
        return 0.0
    return 6.112 * np.exp((17.67 * temp_c) / (temp_c + 243.5))

def vapor_pressure_e(temp_c: float, rh_pct: float) -> float:
    """Actual vapor pressure e in hPa."""
    if temp_c is None or rh_pct is None:
        return 0.0
    return saturation_vapor_pressure_es(temp_c) * (rh_pct / 100.0)
