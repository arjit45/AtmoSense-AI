"""Unit tests for spatial corroboration: neighbour trust and spatial QC.

Exercises neighbour discovery/trust filtering and the spatial QC fallback and
full kriging paths against an isolated in-memory database.
"""
from datetime import datetime, timezone

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.models.raw_observation import Base, RawObservation
from app.models.station import Station
from app.models.trusted_observation import TrustedObservation
from app.pipeline.spatial.neighbour_trust import fetch_trusted_neighbours
from app.pipeline.spatial.spatial_qc import spatial_qc


@pytest.fixture
async def isolated_db():
    """Fresh in-memory SQLite database for each test (no cross-test pollution)."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session = AsyncSession(engine)
    try:
        yield session
    finally:
        await session.close()
        await engine.dispose()


async def seed_station(db: AsyncSession, station_id: str, lat: float, lon: float, status: str = "ACTIVE") -> None:
    """Inserts a station and one trusted observation with temp 25.0."""
    now = datetime.now(timezone.utc)
    db.add(
        Station(
            station_id=station_id, name=station_id, latitude=lat,
            longitude=lon, elevation_m=500.0, status=status,
        )
    )
    await db.flush()
    raw = RawObservation(
        station_id=station_id, timestamp=now,
        temperature_c=25.0, pressure_hpa=1013.25, humidity_rh=60.0,
    )
    db.add(raw)
    await db.flush()
    db.add(
        TrustedObservation(
            raw_obs_id=raw.id, station_id=station_id, timestamp=now,
            t_trusted=25.0, p_trusted=1013.25, rh_trusted=60.0,
        )
    )
    await db.commit()



class TestFetchTrustedNeighbours:
    async def test_returns_empty_when_no_stations(self, isolated_db):
        neighbours = await fetch_trusted_neighbours(
            db=isolated_db,
            target_station_id="TGT",
            target_lat=19.0,
            target_lon=73.0,
            target_timestamp=datetime.now(timezone.utc),
        )
        assert neighbours == []

    async def test_filters_by_distance_and_status(self, isolated_db):
        """Only ACTIVE stations inside the radius are returned."""
        await seed_station(isolated_db, "NB_NEAR", 19.1, 73.0, status="ACTIVE")
        await seed_station(isolated_db, "NB_OFFLINE", 19.05, 73.05, status="OFFLINE")
        await seed_station(isolated_db, "NB_FAR", 30.0, 73.0, status="ACTIVE")

        neighbours = await fetch_trusted_neighbours(
            db=isolated_db,
            target_station_id="TGT",
            target_lat=19.0,
            target_lon=73.0,
            target_timestamp=datetime.now(timezone.utc),
            max_radius_km=100.0,
        )
        ids = [n["station_id"] for n in neighbours]
        assert ids == ["NB_NEAR"]  # far station excluded, offline station excluded

    async def test_neighbour_payload_shape(self, isolated_db):
        """Returned neighbour dicts carry the expected keys."""
        await seed_station(isolated_db, "NB_NEAR", 19.1, 73.0, status="ACTIVE")
        neighbours = await fetch_trusted_neighbours(
            db=isolated_db,
            target_station_id="TGT",
            target_lat=19.0,
            target_lon=73.0,
            target_timestamp=datetime.now(timezone.utc),
        )
        assert len(neighbours) == 1
        n = neighbours[0]
        for key in ("station_id", "latitude", "longitude", "elevation_m", "distance_km",
                    "temperature_c", "pressure_hpa", "humidity_rh", "timestamp"):
            assert key in n
        assert n["temperature_c"] == pytest.approx(25.0)
        assert n["distance_km"] > 0.0


class TestSpatialQC:
    async def test_unknown_station_returns_neutral_evidence(self, isolated_db):
        """No station row -> neutral evidence, kriging estimate mirrors observation."""
        evidence = await spatial_qc(
            {"station_id": "UNKNOWN", "temperature_c": 30.0}, isolated_db
        )
        assert evidence.neighbour_count == 0
        assert evidence.spatial_score == 1.0
        assert evidence.kriging_estimate == 30.0

    async def test_no_neighbours_returns_neutral_evidence(self, isolated_db):
        """Station exists but no neighbours -> neutral evidence."""
        db = isolated_db
        db.add(Station(station_id="SOLO", name="Solo", latitude=19.0, longitude=73.0, elevation_m=500.0))
        await db.commit()
        evidence = await spatial_qc({"station_id": "SOLO", "temperature_c": 28.0}, db)
        assert evidence.neighbour_count == 0
        assert evidence.spatial_score == 1.0
        assert evidence.kriging_estimate == 28.0

    async def test_full_spatial_qc_with_neighbours(self, isolated_db):
        """Station + trusted neighbours -> kriging estimate and spatial score."""
        db = isolated_db
        now = datetime.now(timezone.utc)
        db.add(Station(station_id="TGT", name="Target", latitude=19.0, longitude=73.0, elevation_m=500.0))
        grid = [(19.1, 73.0), (18.9, 73.0), (19.0, 73.1), (19.0, 72.9)]
        for i, (lat, lon) in enumerate(grid):
            db.add(Station(station_id=f"NB{i}", name=f"NB{i}", latitude=lat, longitude=lon, elevation_m=500.0))
        await db.flush()
        for i in range(4):
            raw = RawObservation(station_id=f"NB{i}", timestamp=now, temperature_c=25.0)
            db.add(raw)
            await db.flush()
            db.add(TrustedObservation(raw_obs_id=raw.id, station_id=f"NB{i}", timestamp=now, t_trusted=25.0))
        await db.commit()

        evidence = await spatial_qc(
            {"station_id": "TGT", "temperature_c": 25.2, "timestamp": now.isoformat()},
            db,
        )
        assert evidence.neighbour_count == 4
        assert evidence.kriging_estimate is not None
        assert evidence.kriging_estimate == pytest.approx(25.0, abs=0.5)
        assert evidence.spatial_score > 0.0
        assert evidence.spatial_residual >= 0.0
