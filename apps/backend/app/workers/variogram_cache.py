"""Periodic background task for updating spatial variogram parameters.

Queries recent observation streams across spatial stations, fits empirical variograms,
and updates variogram_cache parameters.
"""

import asyncio
import logging
from typing import List, Tuple

from sqlalchemy import select

from app.config import settings
from app.db.engine import AsyncSessionLocal
from app.models.raw_observation import RawObservation
from app.models.station import Station
from app.pipeline.spatial.variogram_cache import variogram_cache
from app.pipeline.spatial.variogram_fitting import fit_spherical_variogram

logger = logging.getLogger(__name__)


async def update_variogram_parameters() -> None:
    """Fetches recent station observations and updates cached variogram parameters."""
    async with AsyncSessionLocal() as db:
        try:
            # Query recent active stations with lat/lon
            stmt = select(Station).where(
                Station.latitude.isnot(None), Station.longitude.isnot(None)
            )
            res = await db.execute(stmt)
            stations = res.scalars().all()

            if len(stations) < 3:
                logger.debug("Insufficient stations for variogram fitting.")
                return

            st_map = {st.station_id: (st.latitude, st.longitude) for st in stations}
            st_ids = list(st_map.keys())

            # Query recent observations for these stations
            obs_stmt = (
                select(RawObservation).where(RawObservation.station_id.in_(st_ids)).limit(200)
            )
            obs_res = await db.execute(obs_stmt)
            observations = obs_res.scalars().all()

            for var_name in ["temperature_c", "pressure_hpa", "humidity_rh"]:
                coords: List[Tuple[float, float]] = []
                values: List[float] = []

                for obs in observations:
                    val = getattr(obs, var_name, None)
                    if val is not None and obs.station_id in st_map:
                        coords.append(st_map[obs.station_id])
                        values.append(float(val))

                if len(coords) >= 4:
                    defaults = variogram_cache.get_params(var_name)
                    fitted = fit_spherical_variogram(
                        coords,
                        values,
                        default_nugget=defaults["nugget"],
                        default_sill=defaults["sill"],
                        default_range_km=defaults["range_km"],
                    )
                    variogram_cache.update_params(
                        var_name,
                        nugget=fitted["nugget"],
                        sill=fitted["sill"],
                        range_km=fitted["range_km"],
                    )
                    logger.info("Updated variogram for %s: %s", var_name, fitted)
        except Exception as exc:
            logger.warning("Variogram cache update failed: %s", exc)


async def variogram_cache_loop() -> None:
    """Background worker loop executing periodic variogram parameter updates."""
    interval = getattr(settings, "VARIOGRAM_REFRESH_INTERVAL_S", 3600)
    while True:
        try:
            await update_variogram_parameters()
        except asyncio.CancelledError:
            break
        except Exception as exc:
            logger.error("Error in variogram_cache_loop: %s", exc)
        await asyncio.sleep(interval)
