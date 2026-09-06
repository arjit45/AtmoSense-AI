"""Neighbour discovery and trust filtering for spatial corroboration.

Retrieves candidate neighbour stations within maximum search radius,
validates their station status, and fetches time-aligned valid observations.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.station import Station
from app.models.trusted_observation import TrustedObservation
from app.pipeline.spatial.kriging import haversine_distance_km

logger = logging.getLogger(__name__)


async def fetch_trusted_neighbours(
    db: AsyncSession,
    target_station_id: str,
    target_lat: float,
    target_lon: float,
    target_timestamp: datetime,
    max_radius_km: float = 100.0,
    time_window_s: int = 900,
    max_neighbours: int = 8,
) -> List[Dict[str, Any]]:
    """Finds trusted neighbour stations and fetches their time-aligned observations."""
    # 1. Fetch all candidate stations (excluding target)
    stmt_stations = select(Station).where(Station.station_id != target_station_id)
    res_stations = await db.execute(stmt_stations)
    candidate_stations = res_stations.scalars().all()

    # 2. Filter by distance & status
    neighbours_with_dist: List[Tuple[Station, float]] = []
    for st in candidate_stations:
        dist = haversine_distance_km(target_lat, target_lon, st.latitude, st.longitude)
        if dist <= max_radius_km and (
            st.status is None or st.status.upper() in ("ACTIVE", "HEALTHY")
        ):
            neighbours_with_dist.append((st, dist))

    # Sort by distance
    neighbours_with_dist.sort(key=lambda x: x[1])
    neighbours_with_dist = neighbours_with_dist[:max_neighbours]

    if not neighbours_with_dist:
        return []

    neighbour_ids = [st.station_id for st, _ in neighbours_with_dist]
    station_map = {st.station_id: (st, dist) for st, dist in neighbours_with_dist}

    # 3. Query time-aligned trusted observations within time_window_s
    t_start = target_timestamp - timedelta(seconds=time_window_s)
    t_end = target_timestamp + timedelta(seconds=time_window_s)

    stmt_obs = (
        select(TrustedObservation)
        .where(
            TrustedObservation.station_id.in_(neighbour_ids),
            TrustedObservation.timestamp >= t_start,
            TrustedObservation.timestamp <= t_end,
        )
        .order_by(TrustedObservation.timestamp.desc())
    )

    res_obs = await db.execute(stmt_obs)
    trusted_obs_list = res_obs.scalars().all()

    # Keep only the closest observation in time per neighbour station
    seen_stations = set()
    result: List[Dict[str, Any]] = []

    for obs in trusted_obs_list:
        sid = obs.station_id
        if sid not in seen_stations:
            seen_stations.add(sid)
            st_obj, dist = station_map[sid]
            result.append(
                {
                    "station_id": sid,
                    "latitude": st_obj.latitude,
                    "longitude": st_obj.longitude,
                    "elevation_m": st_obj.elevation_m or 0.0,
                    "distance_km": dist,
                    "temperature_c": obs.t_trusted,
                    "pressure_hpa": obs.p_trusted,
                    "humidity_rh": obs.rh_trusted,
                    "timestamp": obs.timestamp,
                }
            )

    return result
