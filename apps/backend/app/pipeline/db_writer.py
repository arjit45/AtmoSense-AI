"""Layer 5: Pure async DB write operations for qc_event, trusted_observation, and sensor_health."""

import logging
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.qc_event import QCEvent
from app.models.sensor_health import SensorHealth
from app.models.trusted_observation import TrustedObservation
from app.pipeline.results import PipelineResult

logger = logging.getLogger(__name__)


async def write_qc_event(db: AsyncSession, result: PipelineResult, raw_obs_id: int) -> QCEvent:
    """Inserts a qc_event record capturing evidence, classification, and metadata."""
    physics_dict = {
        "es_hpa": result.physics_evidence.es_hpa,
        "e_hpa": result.physics_evidence.e_hpa,
        "dew_point_c": result.physics_evidence.dew_point_c,
        "wet_bulb_c": result.physics_evidence.wet_bulb_c,
        "specific_humidity_q": result.physics_evidence.specific_humidity_q,
        "air_density": result.physics_evidence.air_density,
        "barometric_p_sea_level_hpa": result.physics_evidence.barometric_p_sea_level_hpa,
        "rh_expected": result.physics_evidence.rh_expected,
        "rh_residual": result.physics_evidence.rh_residual,
        "violations": result.physics_evidence.violations,
        "is_valid": result.physics_evidence.is_valid,
        "physics_score": result.physics_evidence.physics_score,
    }

    temporal_dict = {
        "z_score": result.temporal_evidence.z_score,
        "cusum_sp": result.temporal_evidence.cusum_sp,
        "cusum_sm": result.temporal_evidence.cusum_sm,
        "persistence_score": result.temporal_evidence.persistence_score,
        "cross_channel_coherence": result.temporal_evidence.cross_channel_coherence,
        "change_point_detected": result.temporal_evidence.change_point_detected,
        "change_point_magnitude": result.temporal_evidence.change_point_magnitude,
        "corroboration_ambiguous": result.corroboration_ambiguous,
        "temporal_score": result.temporal_evidence.temporal_score,
    }

    spatial_dict = {
        "spatial_residual": result.spatial_evidence.spatial_residual,
        "neighbour_count": result.spatial_evidence.neighbour_count,
        "spatial_score": result.spatial_evidence.spatial_score,
    }

    behaviour_dict = {
        "freeze_flag": result.behaviour_evidence.freeze_flag,
        "noise_score": result.behaviour_evidence.noise_score,
        "behaviour_score": result.behaviour_evidence.behaviour_score,
    }

    # Map state to severity
    severity_map = {
        "FAULT": "CRITICAL",
        "SUSPECT": "SUSPICIOUS",
        "DO_NOT_HEAL": "WARNING",
        "RECONSTRUCTED": "NORMAL",
        "UNRESOLVED": "SUSPICIOUS",
        "VALID": "NORMAL",
    }
    event = QCEvent(
        raw_obs_id=raw_obs_id,
        station_id=result.station_id,
        timestamp=result.timestamp,
        anomaly_score=float(1.0 - result.overall_score),
        severity=severity_map.get(result.state, "NORMAL"),
        observation_state=result.state,
        weather_score=float(result.physics_evidence.physics_score),
        fault_score=float(1.0 - result.overall_score),
        confidence=float(result.overall_score),
        root_cause=result.root_cause,
        physics_evidence=physics_dict,
        temporal_evidence=temporal_dict,
        spatial_evidence=spatial_dict,
        behaviour_evidence=behaviour_dict,
        attribution=result.attribution
        if result.attribution
        else {"physics": 0.25, "temporal": 0.25, "spatial": 0.25, "behaviour": 0.25},
        ml_label=None,
        ml_confidence=None,
        model_version_id=None,
    )

    db.add(event)
    await db.flush()
    return event


async def write_trusted_observation(
    db: AsyncSession,
    result: PipelineResult,
    raw_obs_id: int,
    obs: Dict[str, Any],
    qc_event_id: Optional[int] = None,
) -> TrustedObservation:
    """Inserts a trusted_observation record representing validated or reconstructed data."""
    t_val = obs.get("temperature_c", obs.get("t"))
    p_val = obs.get("pressure_hpa", obs.get("p"))
    rh_val = obs.get("humidity_rh", obs.get("rh_pct", obs.get("rh")))

    # Determine source and reconstruction reason based on state
    if result.state == "DO_NOT_HEAL":
        # Healing was refused — trusted values are raw values
        source = "RAW"
        reconstruction_reason = f"DO_NOT_HEAL: {result.root_cause}"
    elif result.state == "RECONSTRUCTED":
        # Healing succeeded — trusted values are reconstructed
        source = "KRIGING"  # Default; actual source from healing cascade
        reconstruction_reason = result.root_cause
    elif result.state == "VALID":
        # Preserved extreme weather — trusted values are raw values
        source = "RAW"
        reconstruction_reason = None
    else:
        # SUSPECT/FAULT/UNRESOLVED — trusted values are raw values
        source = "RAW"
        reconstruction_reason = result.root_cause

    trusted_obs = TrustedObservation(
        raw_obs_id=raw_obs_id,
        qc_event_id=qc_event_id,
        station_id=result.station_id,
        timestamp=result.timestamp,
        t_trusted=float(t_val) if t_val is not None else None,
        p_trusted=float(p_val) if p_val is not None else None,
        rh_trusted=float(rh_val) if rh_val is not None else None,
        t_source=source,
        p_source=source,
        rh_source=source,
        t_uncertainty=0.1,
        p_uncertainty=0.5,
        rh_uncertainty=1.0,
        physics_validated=result.physics_evidence.is_valid,
        reconstruction_reason=reconstruction_reason,
        confidence=float(result.overall_score),
    )

    db.add(trusted_obs)
    await db.flush()
    return trusted_obs


async def upsert_sensor_health(
    db: AsyncSession,
    station_id: str,
    timestamp: datetime,
    cusum_sp: float = 0.0,
    cusum_sm: float = 0.0,
    health_score: float = 100.0,
    maintenance_status: str = "HEALTHY",
    maintenance_reason: Optional[str] = None,
) -> SensorHealth:
    """Inserts or updates current sensor health trajectory for a station."""
    stmt = (
        select(SensorHealth)
        .where(SensorHealth.station_id == station_id)
        .order_by(SensorHealth.timestamp.desc())
    )
    res = await db.execute(stmt)
    existing = res.scalars().first()

    if existing:
        existing.timestamp = timestamp
        # Step 6.3: EWMA smoothing (alpha = 0.20) avoids volatile jumps
        if existing.health_score is not None:
            existing.health_score = round(float(0.80 * existing.health_score + 0.20 * health_score), 2)
        else:
            existing.health_score = float(health_score)
        existing.cusum_sp = float(cusum_sp)
        existing.cusum_sm = float(cusum_sm)
        existing.maintenance_status = maintenance_status
        existing.maintenance_reason = maintenance_reason
        await db.flush()
        return existing
    else:
        health = SensorHealth(
            station_id=station_id,
            timestamp=timestamp,
            health_score=float(health_score),
            cusum_sp=float(cusum_sp),
            cusum_sm=float(cusum_sm),
            anomaly_burden=0.0,
            reconstruction_freq=0.0,
            spatial_residual=0.0,
            maintenance_status=maintenance_status,
            maintenance_reason=maintenance_reason,
        )
        db.add(health)
        await db.flush()
        return health
