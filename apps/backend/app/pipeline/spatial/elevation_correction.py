"""Temperature lapse-rate elevation correction and hypsometric pressure normalisation."""
def lapse_rate_temperature(temp_c: float, elev_source: float, elev_target: float, lapse_rate: float = 0.0065) -> float:
    """Corrects temperature for elevation difference using environmental lapse rate (6.5 °C / 1000m)."""
    if temp_c is None:
        return 0.0
    return temp_c - lapse_rate * (elev_target - elev_source)

def hypsometric_pressure(pressure_hpa: float, elev_source: float, elev_target: float, temp_c: float = 15.0) -> float:
    """Normalises pressure using the hypsometric formula."""
    if pressure_hpa is None:
        return 0.0
    temp_k = temp_c + 273.15
    g0 = 9.80665
    r_air = 287.05
    return pressure_hpa * np.exp(-g0 * (elev_target - elev_source) / (r_air * temp_k))
import numpy as np
