"""Unit tests for the empirical variogram estimation and spherical fitting engine.

Covers the fallback paths (too few points/pairs) and the real fitting path
used by the background variogram worker.
"""
import numpy as np

from app.pipeline.spatial.variogram_fitting import (
    compute_experimental_variogram,
    fit_spherical_variogram,
)


def test_experimental_variogram_fallback_when_few_stations():
    """Fewer than 3 stations -> fallback lag/gamma arrays of n_lags length."""
    lags, gammas = compute_experimental_variogram(
        coords=[(19.0, 73.0), (19.1, 73.0)], values=[20.0, 21.0]
    )
    assert len(lags) == 10
    assert len(gammas) == 10
    assert np.all(gammas == 1.0)


def test_experimental_variogram_fallback_when_no_valid_pairs():
    """Stations whose pairs exceed max_dist_km -> fallback arrays."""
    lags, gammas = compute_experimental_variogram(
        coords=[(10.0, 10.0), (60.0, 60.0), (70.0, 70.0)],
        values=[20.0, 21.0, 22.0],
        max_dist_km=50.0,
    )
    assert len(lags) == len(gammas) == 10
    assert np.all(gammas == 1.0)


def test_experimental_variogram_bins_pairs():
    """With sufficient pairs inside the range, lag centers and gamma means are computed."""
    coords = [(19.0, 73.0), (19.1, 73.0), (18.9, 73.0), (19.0, 73.1)]
    values = [20.0, 21.0, 19.0, 20.0]
    lags, gammas = compute_experimental_variogram(coords, values)
    assert len(lags) == len(gammas) >= 1
    assert np.all(np.array(gammas) >= 0.0)


def test_fit_spherical_variogram_defaults_for_few_points():
    """Fewer than 4 stations -> default parameters returned."""
    params = fit_spherical_variogram(
        coords=[(0.0, 0.0), (1.0, 1.0), (2.0, 2.0)], values=[1.0, 2.0, 3.0]
    )
    assert params == {"nugget": 0.1, "sill": 2.0, "range_km": 60.0}


def test_fit_spherical_variogram_fits_real_data():
    """Monotonically increasing values along a line -> parameters within bounds."""
    coords = [(float(i), float(i % 2)) for i in range(8)]
    values = [float(20.0 + i) for i in range(8)]
    params = fit_spherical_variogram(coords, values)
    assert set(params) == {"nugget", "sill", "range_km"}
    assert 0.001 <= params["nugget"] <= 10.0
    assert 0.01 <= params["sill"] <= 100.0
    assert 5.0 <= params["range_km"] <= 500.0


def test_fit_spherical_variogram_output_types():
    """Fitted parameters must be plain floats."""
    coords = [(float(i), float(i % 2)) for i in range(8)]
    values = [float(20.0 + i) for i in range(8)]
    params = fit_spherical_variogram(coords, values)
    for key in ("nugget", "sill", "range_km"):
        assert isinstance(params[key], float)
