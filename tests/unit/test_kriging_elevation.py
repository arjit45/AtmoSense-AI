"""Unit tests for 3D Spatio-Temporal Elevation-Weighted Kriging."""

import pytest
from app.pipeline.spatial.elevation_correction import (
    correct_pressure_for_elevation,
    correct_temperature_for_elevation,
)
from app.pipeline.spatial.kriging import distance_3d_km, ordinary_kriging_estimate


def test_distance_3d_km():
    """Verifies 3D Euclidean distance incorporating elevation differences in meters."""
    # Two points 10 km apart horizontally, with 1000m (1 km) elevation difference
    d_3d = distance_3d_km(
        lat1=18.5204,
        lon1=73.8567,
        z1_m=560.0,
        lat2=18.5204,
        lon2=73.9467,
        z2_m=1560.0,
        elevation_scale=0.001,
    )
    assert 9.0 <= d_3d <= 10.5


def test_elevation_corrected_kriging_high_altitude():
    """Tests 3D Kriging when target is at high altitude (e.g. Mahabaleshwar 1353m)
    and neighbours are at lower altitude (e.g. Pune 560m, Satara 700m).
    """
    target_coords = (17.9237, 73.6586)  # Mahabaleshwar
    target_elev = 1353.0

    neighbour_coords = [
        (18.5204, 73.8567),  # Pune (approx 70 km away, 560m)
        (17.6805, 74.0183),  # Satara (approx 45 km away, 700m)
    ]
    neighbour_elevs = [560.0, 700.0]

    # Measured raw temperatures at neighbours
    raw_temps = [25.0, 24.0]

    # Lapse rate adjust neighbour temps to Mahabaleshwar elevation (colder by 6.5°C per 1000m)
    corr_temps = [
        correct_temperature_for_elevation(raw_temps[0], neighbour_elevs[0], target_elev),
        correct_temperature_for_elevation(raw_temps[1], neighbour_elevs[1], target_elev),
    ]

    # Estimate at Mahabaleshwar using 3D Kriging
    estimate, variance = ordinary_kriging_estimate(
        target_coords=target_coords,
        neighbour_coords=neighbour_coords,
        neighbour_values=corr_temps,
        neighbour_elevations_m=neighbour_elevs,
        target_elevation_m=target_elev,
    )

    # Expected temperature at Mahabaleshwar should be ~19.5°C to ~20.5°C (due to elevation drop)
    assert 18.0 <= estimate <= 21.5
    assert variance >= 0.0
