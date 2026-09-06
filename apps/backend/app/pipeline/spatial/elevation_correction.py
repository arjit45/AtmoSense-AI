"""Elevation and terrain correction routines for spatial comparison.

Meteorological values measured at different elevations cannot be compared directly
without terrain adjustment:
  1. Temperature lapse rate: Standard environmental lapse rate = 0.0065 °C / m (6.5 °C / 1000m).
     T_ref = T_meas + 0.0065 * (z_meas - z_ref)

  2. Barometric Hypsometric Equation:
     P_ref = P_meas * exp( (g * (z_meas - z_ref)) / (R * T_kelvin) )
     where g = 9.80665 m/s², R = 287.05 J/(kg·K).
"""
import math

STANDARD_LAPSE_RATE_C_PER_M = 0.0065  # 6.5 °C per 1000m
GRAVITY_MS2 = 9.80665
GAS_CONSTANT_DRY_AIR = 287.05

def correct_temperature_for_elevation(
    temp_c: float,
    station_elevation_m: float,
    reference_elevation_m: float,
    lapse_rate: float = STANDARD_LAPSE_RATE_C_PER_M
) -> float:
    """Adjusts temperature to a reference elevation using the environmental lapse rate.

    If candidate station is HIGHER than reference, its measured temp is colder;
    correcting it DOWN to reference elevation adds (z_meas - z_ref) * lapse_rate.
    """
    elevation_diff = station_elevation_m - reference_elevation_m
    return temp_c + (elevation_diff * lapse_rate)


def correct_pressure_for_elevation(
    pressure_hpa: float,
    temp_c: float,
    station_elevation_m: float,
    reference_elevation_m: float
) -> float:
    """Adjusts barometric pressure to a reference elevation using the hypsometric equation."""
    elevation_diff = station_elevation_m - reference_elevation_m
    if abs(elevation_diff) < 0.1:
        return pressure_hpa

    temp_k = temp_c + 273.15
    if temp_k <= 0:
        temp_k = 273.15  # Avoid div by zero or negative absolute temp

    exponent = (GRAVITY_MS2 * elevation_diff) / (GAS_CONSTANT_DRY_AIR * temp_k)
    return pressure_hpa * math.exp(exponent)
