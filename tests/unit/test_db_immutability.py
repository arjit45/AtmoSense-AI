"""Unit test for raw_observation DB immutability triggers (SQLite)."""
import pytest
from datetime import datetime, timezone
from sqlalchemy.exc import IntegrityError, OperationalError
from app.db.engine import engine, AsyncSessionLocal
from app.models.raw_observation import RawObservation, Base


@pytest.mark.asyncio
async def test_raw_observation_insert_allowed():
    """Verify that INSERT into raw_observation succeeds."""
    async with AsyncSessionLocal() as session:
        obs = RawObservation(
            station_id="STATION_TEST_IMMUTABLE",
            timestamp=datetime.now(timezone.utc),
            temperature_c=25.0,
            pressure_hpa=1013.25,
            humidity_rh=50.0,
            edge_state="NORMAL"
        )
        session.add(obs)
        await session.commit()
        await session.refresh(obs)
        assert obs.id is not None


@pytest.mark.asyncio
async def test_raw_observation_update_blocked():
    """Verify that UPDATE on raw_observation is aborted by trigger."""
    async with AsyncSessionLocal() as session:
        obs = RawObservation(
            station_id="STATION_TEST_UPDATE",
            timestamp=datetime.now(timezone.utc),
            temperature_c=20.0,
            edge_state="NORMAL"
        )
        session.add(obs)
        await session.commit()
        await session.refresh(obs)

        # Attempt to update temperature_c
        obs.temperature_c = 99.0
        with pytest.raises((IntegrityError, OperationalError)) as exc_info:
            await session.commit()

        assert "raw_observation is immutable" in str(exc_info.value)


@pytest.mark.asyncio
async def test_raw_observation_delete_blocked():
    """Verify that DELETE on raw_observation is aborted by trigger."""
    async with AsyncSessionLocal() as session:
        obs = RawObservation(
            station_id="STATION_TEST_DELETE",
            timestamp=datetime.now(timezone.utc),
            temperature_c=15.0,
            edge_state="NORMAL"
        )
        session.add(obs)
        await session.commit()

        # Attempt to delete record
        await session.delete(obs)
        with pytest.raises((IntegrityError, OperationalError)) as exc_info:
            await session.commit()

        assert "raw_observation is immutable" in str(exc_info.value)
