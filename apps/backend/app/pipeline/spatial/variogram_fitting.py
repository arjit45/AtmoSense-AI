"""Empirical variogram estimation and parameter fitting engine for Ordinary Kriging.

Calculates experimental semi-variogram gamma(h) from spatial station observations
and fits spherical variogram parameters (nugget, sill, range_km) using non-linear curve fitting.
"""
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy.optimize import curve_fit

from app.pipeline.spatial.kriging import haversine_distance_km, spherical_variogram


def compute_experimental_variogram(
    coords: List[Tuple[float, float]],
    values: List[float],
    n_lags: int = 10,
    max_dist_km: float = 150.0,
) -> Tuple[np.ndarray[Any, Any], np.ndarray[Any, Any]]:
    """Computes experimental lag distances and mean semi-variances gamma(h).

    Returns:
        Tuple[lags, semivariances]: arrays of lag center distances (km) and estimated gamma(h).
    """
    n = len(coords)
    if n < 3:
        # Fallback default lag array if insufficient pairs
        return np.linspace(10.0, max_dist_km, n_lags), np.ones(n_lags)

    distances = []
    semivars = []

    for i in range(n):
        for j in range(i + 1, n):
            d = haversine_distance_km(coords[i][0], coords[i][1], coords[j][0], coords[j][1])
            if 0.0 < d <= max_dist_km:
                gamma_ij = 0.5 * ((values[i] - values[j]) ** 2)
                distances.append(d)
                semivars.append(gamma_ij)

    if len(distances) < 3:
        return np.linspace(10.0, max_dist_km, n_lags), np.ones(n_lags)

    distances_arr = np.array(distances)
    semivars_arr = np.array(semivars)

    bin_edges = np.linspace(0.0, max_dist_km, n_lags + 1)
    lag_centers = []
    gamma_means = []

    for k in range(n_lags):
        mask = (distances_arr >= bin_edges[k]) & (distances_arr < bin_edges[k + 1])
        if np.any(mask):
            lag_centers.append(float(np.mean(distances_arr[mask])))
            gamma_means.append(float(np.mean(semivars_arr[mask])))

    if not lag_centers:
        return np.linspace(10.0, max_dist_km, n_lags), np.ones(n_lags)

    return np.array(lag_centers), np.array(gamma_means)


def fit_spherical_variogram(
    coords: List[Tuple[float, float]],
    values: List[float],
    default_nugget: float = 0.1,
    default_sill: float = 2.0,
    default_range_km: float = 60.0,
) -> Dict[str, float]:
    """Fits spherical variogram parameters (nugget, sill, range_km) to spatial observations."""
    if len(coords) < 4:
        return {"nugget": default_nugget, "sill": default_sill, "range_km": default_range_km}

    lags, gammas = compute_experimental_variogram(coords, values)
    if len(lags) < 3:
        return {"nugget": default_nugget, "sill": default_sill, "range_km": default_range_km}

    def _spherical_model(
        h: np.ndarray[Any, Any], nugget: float, sill: float, range_km: float
    ) -> np.ndarray[Any, Any]:
        return np.array([spherical_variogram(x, nugget, sill, range_km) for x in h])

    try:
        p0 = [default_nugget, default_sill, default_range_km]
        bounds = ([0.001, 0.01, 5.0], [10.0, 100.0, 500.0])
        popt, _ = curve_fit(_spherical_model, lags, gammas, p0=p0, bounds=bounds, maxfev=1000)
        return {
            "nugget": round(float(popt[0]), 4),
            "sill": round(float(popt[1]), 4),
            "range_km": round(float(popt[2]), 2),
        }
    except Exception:
        return {"nugget": default_nugget, "sill": default_sill, "range_km": default_range_km}
