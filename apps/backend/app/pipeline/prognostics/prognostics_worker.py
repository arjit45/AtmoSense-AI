"""Layer 9: Sensor Prognostics Background Worker.

Periodically recalculates sensor health scores, anomaly burdens, and RUL trajectories
for all registered active stations.
"""
import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.engine import AsyncSessionLocal
from app.models.sensor_health import SensorHealth
from app.models.station import Station
from app.pipeline.prognostics.health_score import compute_health_score
from app.pipeline.prognostics.rul_estimator import estimate_remaining_useful_life

logger = logging.getLogger(__name__)


async def update_all_sensor_prognostics(db: AsyncSession) -> None:
    """Updates health trajectories and RUL estimates for all registered stations."""
    stmt = select(Station)
    res = await db.execute(stmt)
    stations = res.scalars().all()

    for st in stations:
        health_stmt = (
            select(SensorHealth)
            .where(SensorHealth.station_id == st.station_id)
            .order_by(SensorHealth.timestamp.desc())
            .limit(50)
        )
        health_res = await db.execute(health_stmt)
        past_health = health_res.scalars().all()

        if not past_health:
            continue

        latest = past_health[0]
        h_score = compute_health_score(
            cusum_sp=latest.cusum_sp or 0.0,
            cusum_sm=latest.cusum_sm or 0.0,
            anomaly_burden=latest.anomaly_burden or 0.0,
            reconstruction_freq=latest.reconstruction_freq or 0.0,
            spatial_residual=latest.spatial_residual or 0.0,
        )

        latest.health_score = h_score

        # Chronological order for RUL degradation trajectory fitting (oldest -> newest)
        chronological = list(reversed(past_health))
        health_history = [float(r.health_score) for r in chronological]
        ts_list = [r.timestamp for r in chronological]
        t0 = ts_list[0]
        timestamps_days = [(ts - t0).total_seconds() / 86400.0 for ts in ts_list]

        rul_res = estimate_remaining_useful_life(health_history, timestamps_days)
        rul_days = rul_res.get("rul_days", 365.0)
        status = rul_res.get("status", "HEALTHY")

        latest.maintenance_status = status
        latest.maintenance_reason = f"RUL: {rul_days:.1f}d | Deg: {rul_res.get('degradation_rate_per_day', 0.0):.3f}/d ({rul_res.get('model_type', 'DEFAULT')})"

    await db.commit()


async def prognostics_worker_loop() -> None:
    """Background worker loop running sensor prognostics updates."""
    while True:
        await asyncio.sleep(settings.HEALTH_UPDATER_INTERVAL_S)
        try:
            async with AsyncSessionLocal() as db:
                await update_all_sensor_prognostics(db)
            logger.debug("Sensor prognostics update completed successfully")
        except Exception as exc:
            logger.error("Error updating sensor prognostics: %s", exc)
