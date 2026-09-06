"""Unit tests for Spatial Corroboration Engine."""
import pytest
import math
from app.pipeline.spatial.elevation_correction import (
    correct_temperature_for_elevation,
    correct_pressure_for_elevation,
)
from app.pipeline.spatial.kriging import (
    haversine_distance_km,
    spherical_variogram,
    ordinary_kriging_estimate,
)
from app.pipeline.spatial.variogram_cache import variogram_cache


def test_elevation_temperature_correction():
    # Station at 500m, reference at 0m. Temp at station = 18.0 °C.
    # Correcting DOWN to reference (0m) adds 500 * 0.0065 = 3.25 °C -> 21.25 °C
    t_corr = correct_temperature_for_elevation(18.0, 500.0, 0.0)
    assert pytest.approx(t_corr, abs=0.01) == 21.25

    # Station at 0m, reference at 1000m. Temp at station = 25.0 °C.
    # Correcting UP to 1000m subtracts 1000 * 0.0065 = 6.5 °C -> 18.5 °C
    t_corr_up = correct_temperature_for_elevation(25.0, 0.0, 1000.0)
    assert pytest.approx(t_corr_up, abs=0.01) == 18.5


def test_elevation_pressure_hypsometric_correction():
    # Station at 100m, reference at 0m. Pressure at 100m = 1000.0 hPa, temp = 20 °C.
    p_corr = correct_pressure_for_elevation(1000.0, 20.0, 100.0, 0.0)
    # Pressure at 0m must be HIGHER than at 100m
    assert p_corr > 1000.0
    assert pytest.approx(p_corr, abs=2.0) == 1011.8


def test_haversine_distance():
    # Mumbai to Pune: ~120 km
    mumbai = (19.0760, 72.8777)
    pune = (18.5204, 73.8567)
    dist = haversine_distance_km(mumbai[0], mumbai[1], pune[0], pune[1])
    assert 115.0 <= dist <= 130.0


def test_variogram_model():
    gamma_zero = spherical_variogram(0.0, nugget=0.1, sill=2.0, range_km=50.0)
    assert gamma_zero == 0.0

    gamma_far = spherical_variogram(100.0, nugget=0.1, sill=2.0, range_km=50.0)
    assert gamma_far == 2.1  # nugget + sill


def test_ordinary_kriging_solver():
    target = (19.0, 73.0)
    neighbours = [(19.1, 73.0), (18.9, 73.0), (19.0, 73.1), (19.0, 72.9)]
    values = [25.0, 25.2, 24.8, 25.0]

    estimate, variance = ordinary_kriging_estimate(
        target_coords=target,
        neighbour_coords=neighbours,
        neighbour_values=values,
    )

    # Symmetric grid around target with values ~25.0 -> estimate should be ~25.0
    assert pytest.approx(estimate, abs=0.1) == 25.0
    assert variance >= 0.0


def test_variogram_cache():
    params = variogram_cache.get_params("temperature_c")
    assert "nugget" in params and "sill" in params and "range_km" in params
