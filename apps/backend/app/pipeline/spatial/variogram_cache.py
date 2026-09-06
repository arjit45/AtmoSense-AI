"""Variogram parameters cache for spatial Kriging interpolation.

Maintains variogram parameters (nugget, sill, range_km) per variable type.
In production, these are periodically updated by a background task fitting empirical variograms.
"""
from typing import Dict

DEFAULT_VARIOGRAMS: Dict[str, Dict[str, float]] = {
    "temperature_c": {"nugget": 0.05, "sill": 1.5, "range_km": 60.0},
    "pressure_hpa": {"nugget": 0.1, "sill": 3.0, "range_km": 120.0},
    "humidity_rh": {"nugget": 0.2, "sill": 5.0, "range_km": 40.0},
}


class VariogramCache:
    """In-memory cache for regional spatial variogram parameters."""

    def __init__(self) -> None:
        self._cache = dict(DEFAULT_VARIOGRAMS)

    def get_params(self, var_name: str) -> Dict[str, float]:
        """Returns variogram parameters for given variable."""
        return self._cache.get(
            var_name, {"nugget": 0.1, "sill": 2.0, "range_km": 50.0}
        )

    def update_params(self, var_name: str, nugget: float, sill: float, range_km: float) -> None:
        """Updates variogram parameters for given variable."""
        self._cache[var_name] = {"nugget": nugget, "sill": sill, "range_km": range_km}


variogram_cache = VariogramCache()
