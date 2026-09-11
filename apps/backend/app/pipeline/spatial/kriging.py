"""Ordinary Kriging spatial interpolation solver.

Calculates spatial estimate and kriging variance given candidate coordinates,
neighbour coordinates, elevation-corrected measurements, and variogram parameters.
"""
import math
from typing import List, Tuple

import numpy as np


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates great-circle distance between two points in km."""
    R = 6371.0  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


def distance_3d_km(
    lat1: float,
    lon1: float,
    z1_m: float,
    lat2: float,
    lon2: float,
    z2_m: float,
    elevation_scale: float = 0.001,
) -> float:
    """Calculates 3D spatial distance incorporating altitude difference in km."""
    d_horiz = haversine_distance_km(lat1, lon1, lat2, lon2)
    d_vert = (z2_m - z1_m) * elevation_scale
    return math.sqrt(d_horiz**2 + d_vert**2)


def spherical_variogram(
    h: float, nugget: float = 0.1, sill: float = 2.0, range_km: float = 50.0
) -> float:
    """Evaluates a spherical variogram model gamma(h)."""
    if h == 0:
        return 0.0
    if h >= range_km:
        return nugget + sill
    return nugget + sill * (1.5 * (h / range_km) - 0.5 * ((h / range_km) ** 3))


def ordinary_kriging_estimate(
    target_coords: Tuple[float, float],
    neighbour_coords: List[Tuple[float, float]],
    neighbour_values: List[float],
    neighbour_elevations_m: List[float] = None,
    target_elevation_m: float = 0.0,
    nugget: float = 0.1,
    sill: float = 2.0,
    range_km: float = 50.0,
    elevation_scale: float = 0.001,
) -> Tuple[float, float]:
    """Solves 3D Ordinary Kriging system of equations for target position.

    Supports elevation-weighted variograms using 3D distance vectors.

    Returns:
        Tuple[estimate, variance]: interpolated value and kriging estimation variance.
    """
    n = len(neighbour_coords)
    if n == 0:
        raise ValueError("At least one neighbour required for Kriging interpolation")

    use_3d = (
        neighbour_elevations_m is not None
        and len(neighbour_elevations_m) == n
    )

    if n == 1:
        # Single neighbour fallback
        if use_3d:
            dist = distance_3d_km(
                target_coords[0],
                target_coords[1],
                target_elevation_m,
                neighbour_coords[0][0],
                neighbour_coords[0][1],
                neighbour_elevations_m[0],
                elevation_scale,
            )
        else:
            dist = haversine_distance_km(
                target_coords[0],
                target_coords[1],
                neighbour_coords[0][0],
                neighbour_coords[0][1],
            )
        var = spherical_variogram(dist, nugget, sill, range_km)
        return neighbour_values[0], float(var)

    # 1. Build Kriging matrix A ((n+1) x (n+1))
    A = np.zeros((n + 1, n + 1))
    for i in range(n):
        for j in range(n):
            if i != j:
                if use_3d:
                    dist = distance_3d_km(
                        neighbour_coords[i][0],
                        neighbour_coords[i][1],
                        neighbour_elevations_m[i],
                        neighbour_coords[j][0],
                        neighbour_coords[j][1],
                        neighbour_elevations_m[j],
                        elevation_scale,
                    )
                else:
                    dist = haversine_distance_km(
                        neighbour_coords[i][0],
                        neighbour_coords[i][1],
                        neighbour_coords[j][0],
                        neighbour_coords[j][1],
                    )
                A[i, j] = spherical_variogram(dist, nugget, sill, range_km)
            else:
                A[i, j] = 0.0

    A[n, :n] = 1.0
    A[:n, n] = 1.0
    A[n, n] = 0.0

    # 2. Build RHS vector b ((n+1) x 1)
    b = np.zeros(n + 1)
    for i in range(n):
        if use_3d:
            dist = distance_3d_km(
                target_coords[0],
                target_coords[1],
                target_elevation_m,
                neighbour_coords[i][0],
                neighbour_coords[i][1],
                neighbour_elevations_m[i],
                elevation_scale,
            )
        else:
            dist = haversine_distance_km(
                target_coords[0],
                target_coords[1],
                neighbour_coords[i][0],
                neighbour_coords[i][1],
            )
        b[i] = spherical_variogram(dist, nugget, sill, range_km)
    b[n] = 1.0

    # 3. Solve A * w = b
    try:
        w = np.linalg.solve(A, b)
    except np.linalg.LinAlgError:
        # Fallback to pseudo-inverse if singular matrix
        w = np.linalg.pinv(A) @ b

    weights = w[:n]
    lagrange_mult = w[n]

    # 4. Estimate value and variance
    estimate = float(np.sum(weights * np.array(neighbour_values)))
    variance = float(np.sum(weights * b[:n]) + lagrange_mult)

    # Ensure non-negative variance
    variance = max(0.0, variance)

    return estimate, variance

