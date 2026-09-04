"""Layer 0: Async append-only DB write store (no update/delete ever)."""
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.raw_observation import RawObservation

async def store_raw_observation(session: AsyncSession, observation_data: dict) -> RawObservation:
    raw_obs = RawObservation(**observation_data)
    session.add(raw_obs)
    await session.commit()
    return raw_obs
