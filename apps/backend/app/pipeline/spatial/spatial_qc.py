"""Spatial Quality Control Orchestrator module.

Executes terrain alignment, Ordinary Kriging spatial estimation across neighbours,
and calculates spatial Residuals and Spatial Score.
"""

import logging
import math
import time
from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.station import Station
from app.pipeline.results import SpatialEvidence
from app.pipeline.spatial.elevation_correction import (
    correct_temperature_for_elevation,
)
from app.pipeline.spatial.kriging import ordinary_kriging_estimate
from app.pipeline.spatial.neighbour_trust import fetch_trusted_neighbours
from app.pipeline.spatial.variogram_cache import variogram_cache

logger = logging.getLogger(__name__)

_STATION_LOC_CACHE: Dict[str, Dict[str, Any]] = {}
_STATION_LOC_CACHE_TIME: Dict[str, float] = {}
_CACHE_TTL_S: float = 300.0


def invalidate_station_loc_cache(station_id: str | None = None) -> None:
    """Invalidate memory cache for a specific station or all stations."""
    if station_id:
        _STATION_LOC_CACHE.pop(station_id, None)
        _STATION_LOC_CACHE_TIME.pop(station_id, None)
    else:
        _STATION_LOC_CACHE.clear()
        _STATION_LOC_CACHE_TIME.clear()


async def spatial_qc(obs: Dict[str, Any], db: AsyncSession) -> SpatialEvidence:
    """Performs spatial corroboration QC for candidate observation against
    surrounding AWS network.
    """
    station_id = obs.get("station_id", "UNKNOWN")
    temp_c = obs.get("temperature_c")
    io_time_s = 0.0

    now_t = time.time()
    # Fetch station location & elevation metadata (cached in memory with TTL)
    if station_id in _STATION_LOC_CACHE and (now_t - _STATION_LOC_CACHE_TIME.get(station_id, 0.0) < _CACHE_TTL_S):
        st_data = _STATION_LOC_CACHE[station_id]
        target_lat = st_data["latitude"]
        target_lon = st_data["longitude"]
        target_elev = st_data["elevation_m"]
    else:
        t_io_s = time.perf_counter()
        stmt = select(Station).where(Station.station_id == station_id)
        res = await db.execute(stmt)
        st = res.scalars().first()
        io_time_s += time.perf_counter() - t_io_s

        if not st or st.latitude is None or st.longitude is None:
            # Unknown station location fallback
            return SpatialEvidence(
                spatial_residual=0.0,
                neighbour_count=0,
                spatial_score=1.0,
                kriging_estimate=temp_c,
                kriging_variance=1.0,
                io_time_s=io_time_s,
            )
        target_lat = float(st.latitude)
        target_lon = float(st.longitude)
        target_elev = float(st.elevation_m if st.elevation_m is not None else 0.0)
        _STATION_LOC_CACHE[station_id] = {
            "latitude": target_lat,
            "longitude": target_lon,
            "elevation_m": target_elev,
        }
        _STATION_LOC_CACHE_TIME[station_id] = now_t

    raw_ts = obs.get("timestamp")
    if isinstance(raw_ts, str):
        target_ts = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
    elif isinstance(raw_ts, datetime):
        target_ts = raw_ts
    else:
        target_ts = datetime.now(timezone.utc)

    # 1. Fetch trusted neighbours
    t_io_n = time.perf_counter()
    neighbours = await fetch_trusted_neighbours(
        db=db,
        target_station_id=station_id,
        target_lat=target_lat,
        target_lon=target_lon,
        target_timestamp=target_ts,
    )
    io_time_s += time.perf_counter() - t_io_n

    if not neighbours:
        # Zero neighbours available
        return SpatialEvidence(
            spatial_residual=0.0,
            neighbour_count=0,
            spatial_score=1.0,
            kriging_estimate=temp_c,
            kriging_variance=1.0,
            io_time_s=io_time_s,
        )

    # 2. Elevation correction & data prep for Temperature Kriging
    neighbour_coords = []
    neighbour_values = []
    neighbour_elevations = []

    for n in neighbours:
        n_temp = n.get("temperature_c")
        if n_temp is not None and n_temp != 0.0:
            # Correct neighbour temperature to candidate station elevation
            n_elev = n.get("elevation_m", 0.0)
            n_temp_corr = correct_temperature_for_elevation(
                temp_c=n_temp,
                station_elevation_m=n_elev,
                reference_elevation_m=target_elev,
            )
            neighbour_coords.append((n["latitude"], n["longitude"]))
            neighbour_values.append(n_temp_corr)
            neighbour_elevations.append(n_elev)

    if not neighbour_coords or temp_c is None:
        return SpatialEvidence(
            spatial_residual=0.0,
            neighbour_count=len(neighbours),
            spatial_score=1.0,
            kriging_estimate=temp_c,
            kriging_variance=1.0,
        )

    # 3. Perform 3D Kriging interpolation
    v_params = variogram_cache.get_params("temperature_c")
    try:
        estimate, variance = ordinary_kriging_estimate(
            target_coords=(target_lat, target_lon),
            neighbour_coords=neighbour_coords,
            neighbour_values=neighbour_values,
            neighbour_elevations_m=neighbour_elevations,
            target_elevation_m=target_elev,
            nugget=v_params["nugget"],
            sill=v_params["sill"],
            range_km=v_params["range_km"],
        )
    except Exception as exc:
        logger.warning("Kriging interpolation failed: %s", exc)
        return SpatialEvidence(
            spatial_residual=0.0,
            neighbour_count=len(neighbours),
            spatial_score=1.0,
            kriging_estimate=temp_c,
            kriging_variance=1.0,
            io_time_s=io_time_s,
        )

    # 4. Calculate spatial residual & score using Gaussian confidence decay
    residual = abs(temp_c - estimate)
    # Std-dev floor is configurable: a tight neighbour cluster must not mask a
    # real disagreement (see SPATIAL_STD_DEV_FLOOR in config).
    std_dev = max(settings.SPATIAL_STD_DEV_FLOOR, variance**0.5)

    # Z-score of spatial residual relative to kriging std dev
    z_spatial = residual / std_dev

    # Smooth Gaussian decay: z=0 -> 1.0; z=2.5 -> ~0.60; z=5.0 -> ~0.13
    spatial_score = float(math.exp(-0.5 * (z_spatial / 2.5) ** 2))

    return SpatialEvidence(
        spatial_residual=float(residual),
        neighbour_count=len(neighbours),
        spatial_score=float(spatial_score),
        kriging_estimate=float(estimate),
        kriging_variance=float(variance),
        io_time_s=io_time_s,
    )
