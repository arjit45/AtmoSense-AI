"""Anomalies API Endpoints.

Provides filterable query endpoints for quality control anomaly events.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt import get_db_session, require_role
from app.models.qc_event import QCEvent

router = APIRouter()


@router.get("", response_model=List[Dict[str, Any]])
async def get_anomalies(
    station_id: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db_session),
    current_user: Dict[str, Any] = Depends(require_role("viewer")),
) -> List[Dict[str, Any]]:
    """Retrieves list of QC anomaly events with optional station and state filtering."""
    stmt = select(QCEvent).order_by(
        case(
            (QCEvent.observation_state.in_(["RECONSTRUCTED", "SUSPECT", "FAULT", "DO_NOT_HEAL", "UNRESOLVED"]), 0),
            else_=1,
        ),
        QCEvent.anomaly_score.desc().nullslast(),
        QCEvent.timestamp.desc(),
    )

    if station_id:
        stmt = stmt.where(QCEvent.station_id == station_id)
    if state:
        stmt = stmt.where(QCEvent.observation_state == state.upper())

    stmt = stmt.limit(limit)
    res = await db.execute(stmt)
    events = res.scalars().all()

    return [
        {
            "id": ev.id,
            "raw_obs_id": ev.raw_obs_id,
            "station_id": ev.station_id,
            "timestamp": ev.timestamp.isoformat(),
            "anomaly_score": ev.anomaly_score,
            "severity": ev.severity,
            "observation_state": ev.observation_state,
            "root_cause": ev.root_cause,
            "confidence": ev.confidence,
            "corroboration_ambiguous": bool(
                (ev.temporal_evidence or {}).get("corroboration_ambiguous", False)
            )
            if isinstance(ev.temporal_evidence, dict)
            else False,
            "physics_evidence": ev.physics_evidence,
            "temporal_evidence": ev.temporal_evidence,
            "spatial_evidence": ev.spatial_evidence,
            "behaviour_evidence": ev.behaviour_evidence,
        }
        for ev in events
    ]
