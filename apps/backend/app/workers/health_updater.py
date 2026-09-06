"""Periodic sensor health trajectory calculation task.

FORWARD-COMPATIBILITY NOTE (HA/DR):
    This loop currently runs in-process. In a K8s Deployment with multiple replicas,
    use a distributed lock (e.g. Redis SETNX) or a K8s CronJob to ensure only one
    replica runs the health updater calculation at a time.
"""
import asyncio
import logging

from app.config import settings

logger = logging.getLogger(__name__)

async def health_updater_loop() -> None:
    """Periodically updates sensor health trajectories."""
    while True:
        await asyncio.sleep(settings.HEALTH_UPDATER_INTERVAL_S)
        # TODO Phase 3: Recalculate health trajectories & update sensor_health records
        logger.debug("Health updater heartbeat (interval=%ds)", settings.HEALTH_UPDATER_INTERVAL_S)
