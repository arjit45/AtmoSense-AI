import pytest
from datetime import datetime, timezone
from sqlalchemy import select
from app.db.engine import AsyncSessionLocal
from app.pipeline.orchestrator import process_observation
from app.models.qc_event import QCEvent
from app.models.trusted_observation import TrustedObservation
from app.models.sensor_health import SensorHealth
from app.models.raw_observation import RawObservation
from app.models.station import Station
from app.models.device_token import DeviceToken

@pytest.mark.asyncio
async def test_full_pipeline_orchestration_and_db_persistence():
    async with AsyncSessionLocal() as db:
        # Seed test station and device token if not exists
        station_id = "test-aws-pipeline-01"
        res_st = await db.execute(select(Station).where(Station.station_id == station_id))
        st = res_st.scalars().first()
        if not st:
            st = Station(station_id=station_id, name="Test Station Pipeline", latitude=19.07, longitude=72.87, elevation_m=10.0)
            db.add(st)
            await db.commit()

        # Seed raw observation
        raw = RawObservation(
            station_id=station_id,
            timestamp=datetime.now(timezone.utc),
            temperature_c=25.0,
            pressure_hpa=1013.25,
            humidity_rh=60.0,
            edge_state="SUSPICIOUS"
        )
        db.add(raw)
        await db.commit()
        await db.refresh(raw)

        obs = {
            "obs_id": raw.id,
            "station_id": station_id,
            "timestamp": raw.timestamp.isoformat(),
            "temperature_c": 25.0,
            "pressure_hpa": 1013.25,
            "humidity_rh": 60.0,
            "edge_state": "SUSPICIOUS"
        }

        # Run process_observation
        result = await process_observation(obs, db)
        assert result.station_id == station_id
        assert result.physics_evidence.is_valid is True
        assert result.state in ("VALID", "SUSPECT", "FAULT")

        # Verify DB records were written
        qc_res = await db.execute(select(QCEvent).where(QCEvent.raw_obs_id == raw.id))
        qc_row = qc_res.scalars().first()
        assert qc_row is not None
        assert qc_row.station_id == station_id

        trusted_res = await db.execute(select(TrustedObservation).where(TrustedObservation.raw_obs_id == raw.id))
        trusted_row = trusted_res.scalars().first()
        assert trusted_row is not None
        assert trusted_row.t_trusted == 25.0

        health_res = await db.execute(select(SensorHealth).where(SensorHealth.station_id == station_id).order_by(SensorHealth.timestamp.desc()))
        health_row = health_res.scalars().first()
        assert health_row is not None
        assert health_row.health_score > 0.0
