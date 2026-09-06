"""Layer 0: Async append-only DB write store (no update/delete ever)."""

from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.raw_observation import RawObservation


async def store_raw_observation(
    session: AsyncSession, observation_data: Dict[str, Any]
) -> RawObservation:
    """Insert a raw observation row. This table is APPEND ONLY — never update or delete."""
    raw_obs = RawObservation(**observation_data)
    session.add(raw_obs)
    await session.commit()
    await session.refresh(raw_obs)  # populate server-generated id and created_at
    return raw_obs
