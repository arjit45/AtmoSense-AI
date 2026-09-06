"""Outage monitor: periodic regional outage fraction tracker.

FORWARD-COMPATIBILITY NOTE (HA/DR):
    This loop currently runs in-process. In a K8s Deployment with multiple replicas,
    use a distributed lock (e.g. Redis SETNX) or a K8s CronJob to ensure only one
    replica runs the outage fraction calculation at a time.

    Future: Publish outage metrics to OpenTelemetry / Prometheus gauges here.
    Replace the asyncio.sleep loop with a Kubernetes CronJob spec when needed.
"""
import asyncio
import logging

from app.config import settings

logger = logging.getLogger(__name__)

async def outage_monitor_loop() -> None:
    """Periodically recalculates regional outage fractions from sensor health data."""
    while True:
        await asyncio.sleep(settings.OUTAGE_MONITOR_INTERVAL_S)
        # TODO Phase 3: Query sensor_health, calculate outage fraction, persist or alert
        logger.debug("Outage monitor heartbeat (interval=%ds)", settings.OUTAGE_MONITOR_INTERVAL_S)
