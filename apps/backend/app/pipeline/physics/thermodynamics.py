"""Layer 2: Magnus/Tetens thermodynamic computations.

Saturation vapor pressure, vapor pressure, dew point, wet-bulb temperature,
specific humidity, air density, and sea-level barometric pressure reduction.
"""

import math
from typing import Optional


def saturation_vapor_pressure_es(temp_c: float) -> float:
    """Magnus/Tetens formula for saturation vapor pressure es(T) in hPa."""
    if temp_c is None:
        return 0.0
    return 6.112 * math.exp((17.67 * temp_c) / (temp_c + 243.5))


def vapor_pressure_e(temp_c: float, rh_pct: float) -> float:
    """Actual vapor pressure e in hPa."""
    if temp_c is None or rh_pct is None:
        return 0.0
    return saturation_vapor_pressure_es(temp_c) * (rh_pct / 100.0)


def dew_point_c(temp_c: float, rh_pct: float) -> float:
    """Computes dew point temperature Td in °C using Magnus formula inversion."""
    if temp_c is None or rh_pct is None:
        return 0.0
    if rh_pct <= 0.0:
        return -80.0
    if rh_pct >= 100.0:
        return float(temp_c)

    # Magnus inversion: gamma = (a * T) / (b + T)
    #                  + ln(RH / 100)
    a = 17.67
    b = 243.5
    rh_clamped = max(1e-4, min(100.0, float(rh_pct)))
    gamma = (a * temp_c) / (b + temp_c) + math.log(rh_clamped / 100.0)

    denom = a - gamma
    if abs(denom) < 1e-6:
        return float(temp_c)
    return (b * gamma) / denom


def wet_bulb_temperature_c(temp_c: float, rh_pct: float, pressure_hpa: float = 1013.25) -> float:
    """Computes wet-bulb temperature Twb in °C using Stull (2011) empirical
    psychrometric formula.
    """
    if temp_c is None or rh_pct is None:
        return 0.0

    t = float(temp_c)
    rh = max(0.0, min(100.0, float(rh_pct)))

    twb = (
        t * math.atan(0.151977 * math.sqrt(rh + 8.313659))
        + math.atan(t + rh)
        - math.atan(rh - 1.676331)
        + 0.00391838 * (rh**1.5) * math.atan(0.023101 * rh)
        - 4.686035
    )
    return float(twb)


def specific_humidity_q(temp_c: float, pressure_hpa: float, rh_pct: float) -> float:
    """Computes specific humidity q in kg/kg."""
    if temp_c is None or pressure_hpa is None or rh_pct is None:
        return 0.0
    if pressure_hpa <= 0.0:
        return 0.0

    e = vapor_pressure_e(temp_c, rh_pct)
    denom = pressure_hpa - 0.378 * e
    if denom <= 1e-4:
        return 0.0
    return (0.622 * e) / denom


def air_density(temp_c: float, pressure_hpa: float, rh_pct: float) -> float:
    """Computes moist air density rho in kg/m³ using ideal gas law for dry air + vapor mixture."""
    if temp_c is None or pressure_hpa is None or rh_pct is None:
        return 0.0

    tk = temp_c + 273.15
    if tk <= 0.0:
        return 0.0

    e_hpa = vapor_pressure_e(temp_c, rh_pct)
    p_pa = pressure_hpa * 100.0
    e_pa = e_hpa * 100.0
    p_dry_pa = p_pa - e_pa

    rd = 287.058  # Gas constant dry air J/(kg K)
    rv = 461.495  # Gas constant water vapor J/(kg K)

    rho_dry = p_dry_pa / (rd * tk)
    rho_vapor = e_pa / (rv * tk)
    return max(0.0, rho_dry + rho_vapor)


def barometric_pressure_sea_level(
    pressure_hpa: float, temp_c: Optional[float], elevation_m: float = 0.0
) -> float:
    """Reduces station pressure to sea-level pressure P0 using international barometric formula."""
    if pressure_hpa is None:
        return 0.0
    if elevation_m == 0.0 or temp_c is None:
        return float(pressure_hpa)

    lapse_rate_k_per_m = 0.0065
    tk_station = temp_c + 273.15 + (lapse_rate_k_per_m * elevation_m)
    if tk_station <= 0.0:
        return float(pressure_hpa)

    # Exponent g*M / (R*L) = 9.80665 * 0.0289644 / (8.31447 * 0.0065) ~ 5.257
    exponent = 5.257
    base = 1.0 - (lapse_rate_k_per_m * elevation_m) / tk_station
    if base <= 0.0:
        return float(pressure_hpa)
    return float(pressure_hpa * (base ** (-exponent)))
