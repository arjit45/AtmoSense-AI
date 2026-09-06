"""Self-Healing Audit API Endpoints.

Provides query endpoints for self-healing value reconstructions and audit trails.
"""
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt import get_db_session, require_role
from app.models.trusted_observation import TrustedObservation

router = APIRouter()


@router.get("", response_model=List[Dict[str, Any]])
async def get_healing_audit_log(
    station_id: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db_session),
    current_user: Dict[str, Any] = Depends(require_role("viewer")),
) -> List[Dict[str, Any]]:
    """Retrieves self-healing reconstruction audit trail."""
    stmt = (
        select(TrustedObservation)
        .where(TrustedObservation.reconstruction_reason.isnot(None))
        .order_by(TrustedObservation.timestamp.desc())
    )

    if station_id:
        stmt = stmt.where(TrustedObservation.station_id == station_id)

    stmt = stmt.limit(limit)
    res = await db.execute(stmt)
    rows = res.scalars().all()

    return [
        {
            "id": r.id,
            "raw_obs_id": r.raw_obs_id,
            "station_id": r.station_id,
            "timestamp": r.timestamp.isoformat(),
            "t_trusted": r.t_trusted,
            "p_trusted": r.p_trusted,
            "rh_trusted": r.rh_trusted,
            "t_source": r.t_source,
            "reconstruction_reason": r.reconstruction_reason,
            "confidence": r.confidence,
        }
        for r in rows
    ]
