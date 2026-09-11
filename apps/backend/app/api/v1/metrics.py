"""Prometheus Metrics Export Endpoint.

Provides standard Prometheus-format metrics for production monitoring,
alertmanager integration, and Grafana dashboards.
"""
from datetime import datetime, timezone
from fastapi import APIRouter, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends

from app.auth.jwt import get_db_session
from app.models.qc_event import QCEvent
from app.models.sensor_health import SensorHealth
from app.models.trusted_observation import TrustedObservation

router = APIRouter()


@router.get("/metrics", response_class=Response)
async def prometheus_metrics(db: AsyncSession = Depends(get_db_session)) -> Response:
    """Exports Prometheus-compatible metrics for AtmoSense AI operations."""
    lines = []

    # 1. Total QC Events Count
    res_total = await db.execute(select(func.count(QCEvent.id)))
    total_qc = res_total.scalar() or 0

    lines.append("# HELP atmosense_qc_events_total Total number of QC events analyzed.")
    lines.append("# TYPE atmosense_qc_events_total counter")
    lines.append(f"atmosense_qc_events_total {total_qc}")

    # 2. QC Events by Observation State
    res_states = await db.execute(
        select(QCEvent.observation_state, func.count(QCEvent.id)).group_by(QCEvent.observation_state)
    )
    lines.append("# HELP atmosense_qc_state_total Total QC observations grouped by state.")
    lines.append("# TYPE atmosense_qc_state_total counter")
    for state, count in res_states.all():
        st_clean = (state or "UNKNOWN").lower()
        lines.append(f'atmosense_qc_state_total{{state="{st_clean}"}} {count}')

    # 3. Trusted Reconstructed Observations Count
    res_recon = await db.execute(
        select(func.count(TrustedObservation.id)).where(TrustedObservation.t_source != "RAW")
    )
    total_recon = res_recon.scalar() or 0
    lines.append("# HELP atmosense_healing_reconstructions_total Total self-healed reconstructed observations.")
    lines.append("# TYPE atmosense_healing_reconstructions_total counter")
    lines.append(f"atmosense_healing_reconstructions_total {total_recon}")

    # 4. Sensor Health Averages by Station
    res_health = await db.execute(
        select(SensorHealth.station_id, SensorHealth.health_score, SensorHealth.maintenance_status)
    )
    lines.append("# HELP atmosense_sensor_health_score Current sensor health score (0-100).")
    lines.append("# TYPE atmosense_sensor_health_score gauge")
    for st_id, score, maint in res_health.all():
        score_val = float(score if score is not None else 100.0)
        maint_clean = (maint or "HEALTHY").lower()
        lines.append(f'atmosense_sensor_health_score{{station="{st_id}",status="{maint_clean}"}} {score_val:.2f}')

    body = "\n".join(lines) + "\n"
    return Response(content=body, media_type="text/plain; version=0.0.4; charset=utf-8")
