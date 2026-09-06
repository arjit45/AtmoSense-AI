"""Unit tests for the Self-Healing Cascade Orchestrator.

Covers the confidence-gate rejection paths, the Tier-2 Ridge and Tier-3
Climatology fallback paths, and the full Tier-1 Kriging path against an
isolated in-memory database.
"""
from datetime import datetime, timezone

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.models.raw_observation import Base, RawObservation
from app.models.station import Station
from app.models.trusted_observation import TrustedObservation
from app.pipeline.healing.healing_orchestrator import (
    HealingResult,
    execute_self_healing_cascade,
)
from app.pipeline.healing.tier2_ridge import reconstruct_tier2_ridge
from app.pipeline.hypothesis.hypothesis_engine import HypothesisDecision


def make_diagnose_hyp(confidence: float) -> HypothesisDecision:
    """Helper: DIAGNOSE hypothesis with the given confidence."""
    return HypothesisDecision(
        decision="DIAGNOSE",
        state="FAULT",
        confidence=confidence,
        weather_score=0.1,
        fault_score=0.9,
        primary_root_cause="sensor_freeze",
    )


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


async def seed_neighbour_network(db: AsyncSession, target_temp: float = 25.0) -> None:
    """Inserts a target station plus 4 trusted neighbours with observations."""
    now = datetime.now(timezone.utc)
    db.add(
        Station(
            station_id="TGT", name="Target", latitude=19.0, longitude=73.0,
            elevation_m=500.0,
        )
    )
    grid = [(19.1, 73.0), (18.9, 73.0), (19.0, 73.1), (19.0, 72.9)]
    for i, (lat, lon) in enumerate(grid):
        db.add(
            Station(
                station_id=f"NB{i}", name=f"Neighbour {i}", latitude=lat,
                longitude=lon, elevation_m=500.0,
            )
        )
    await db.flush()
    for i in range(4):
        raw = RawObservation(
            station_id=f"NB{i}", timestamp=now,
            temperature_c=target_temp, pressure_hpa=1013.25, humidity_rh=60.0,
        )
        db.add(raw)
        await db.flush()
        db.add(
            TrustedObservation(
                raw_obs_id=raw.id, station_id=f"NB{i}", timestamp=now,
                t_trusted=target_temp, p_trusted=1013.25, rh_trusted=60.0,
            )
        )
    await db.commit()



class TestHealingOrchestrator:
    async def test_gate_rejects_low_confidence(self, isolated_db):
        """Confidence below the gate threshold -> NONE, not healed."""
        result = await execute_self_healing_cascade(
            obs={"station_id": "X", "temperature_c": 20.0},
            hypothesis=make_diagnose_hyp(0.5),
            db=isolated_db,
            history_t=[], history_p=[], history_rh=[],
        )
        assert result.tier_used == "NONE"
        assert result.is_healed is False
        assert result.healing_confidence == 0.0
        assert isinstance(result, HealingResult)

    async def test_gate_rejects_regional_outage(self, isolated_db):
        """High regional outage fraction -> NONE, not healed."""
        result = await execute_self_healing_cascade(
            obs={"station_id": "X", "temperature_c": 20.0},
            hypothesis=make_diagnose_hyp(0.9),
            db=isolated_db,
            history_t=[], history_p=[], history_rh=[],
            regional_outage_fraction=0.5,
        )
        assert result.tier_used == "NONE"
        assert result.is_healed is False

    async def test_tier2_ridge_reconstruction(self, isolated_db):
        """No spatial neighbours -> Tier-2 Ridge uses temperature history."""
        result = await execute_self_healing_cascade(
            obs={
                "station_id": "UNKNOWN", "temperature_c": 30.0,
                "pressure_hpa": 1000.0, "humidity_rh": 55.0,
            },
            hypothesis=make_diagnose_hyp(0.9),
            db=isolated_db,
            history_t=[20.0, 21.0, 22.0],
            history_p=[1000.0, 1001.0, 1002.0],
            history_rh=[50.0, 51.0, 52.0],
        )
        assert result.is_healed is True
        assert result.tier_used == "TIER_2_RIDGE"
        assert result.reconstructed_obs["temperature_c"] == pytest.approx(21.0, abs=0.001)
        assert result.healing_confidence == pytest.approx(0.80)

    async def test_tier3_climatology_fallback(self, isolated_db):
        """No spatial neighbours and no history -> Tier-3 climatology fallback."""
        result = await execute_self_healing_cascade(
            obs={
                "station_id": "UNKNOWN", "temperature_c": 30.0,
                "pressure_hpa": 1000.0, "humidity_rh": 55.0,
            },
            hypothesis=make_diagnose_hyp(0.9),
            db=isolated_db,
            history_t=[], history_p=[], history_rh=[],
        )
        assert result.is_healed is True
        assert result.tier_used == "TIER_3_CLIMATOLOGY"
        assert result.healing_confidence == pytest.approx(0.50)
        assert 0.0 <= result.reconstructed_obs["temperature_c"] <= 45.0

    async def test_tier1_kriging_reconstruction(self, isolated_db):
        """Trusted neighbours present -> Tier-1 Kriging imputation succeeds."""
        await seed_neighbour_network(isolated_db, target_temp=25.0)
        result = await execute_self_healing_cascade(
            obs={
                "station_id": "TGT", "temperature_c": 25.2,
                "pressure_hpa": 1000.0, "humidity_rh": 55.0,
            },
            hypothesis=make_diagnose_hyp(0.9),
            db=isolated_db,
            history_t=[], history_p=[], history_rh=[],
        )
        assert result.is_healed is True
        assert result.tier_used == "TIER_1_KRIGING"
        assert result.healing_confidence >= 0.70
        assert result.reconstructed_obs["temperature_c"] == pytest.approx(25.0, abs=0.5)


class TestTier2Ridge:
    def test_insufficient_history_returns_none(self):
        assert reconstruct_tier2_ridge("temperature_c", [20.0], [1010.0], [60.0]) == (None, 0.0)

    def test_temperature_ridge_estimate(self):
        val, conf = reconstruct_tier2_ridge(
            "temperature_c", [20.0, 21.0, 22.0], [1010.0, 1011.0, 1012.0], [60.0, 61.0, 62.0]
        )
        assert val == pytest.approx(21.0)
        assert conf == pytest.approx(0.80)

    def test_pressure_ridge_estimate(self):
        val, conf = reconstruct_tier2_ridge(
            "pressure_hpa", [20.0, 21.0, 22.0], [1000.0, 1001.0, 1002.0], [60.0, 61.0, 62.0]
        )
        assert val == pytest.approx(1001.0)
        assert conf == pytest.approx(0.80)

    def test_humidity_ridge_estimate(self):
        val, conf = reconstruct_tier2_ridge(
            "humidity_rh", [20.0, 21.0, 22.0], [1000.0, 1001.0, 1002.0], [58.0, 59.0, 60.0]
        )
        assert val == pytest.approx(59.0)
        assert conf == pytest.approx(0.80)

    def test_unknown_variable_returns_none(self):
        assert reconstruct_tier2_ridge(
            "wind_speed_ms", [20.0, 21.0, 22.0], [1000.0, 1001.0, 1002.0], [60.0, 61.0, 62.0]
        ) == (None, 0.0)
