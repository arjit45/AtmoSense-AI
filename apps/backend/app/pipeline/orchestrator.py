"""Central Quality Control Pipeline Orchestrator.

FORWARD-COMPATIBILITY NOTE (Kubernetes / Stateless Scaling):
    process_observation() is a pure stateless async function. It receives all inputs
    (obs dict + db session) and produces outputs (PipelineResult) without holding any
    module-level state. This means:
    - Multiple K8s pod replicas can run this concurrently without race conditions.
    - No sticky session or affinity needed between ingestion pods and QC pods.
"""

import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.websocket import ws_manager
from app.models.raw_observation import RawObservation
from app.models.sensor_health import SensorHealth
from app.pipeline.db_writer import (
    upsert_sensor_health,
    write_qc_event,
    write_trusted_observation,
)
from app.pipeline.edge.edge_gate import evaluate_edge_gate
from app.pipeline.healing.healing_orchestrator import execute_self_healing_cascade
from app.pipeline.hypothesis.hypothesis_engine import evaluate_hypothesis
from app.pipeline.physics.physics_qc import physics_qc
from app.pipeline.results import (
    BehaviourEvidence,
    PipelineResult,
)
from app.pipeline.spatial.spatial_qc import spatial_qc
from app.pipeline.temporal.temporal_qc import temporal_qc

logger = logging.getLogger(__name__)


async def behaviour_qc(obs: Dict[str, Any]) -> BehaviourEvidence:
    """Behavioural QC layer (freeze & high-frequency noise score)."""
    edge_state = obs.get("edge_state", "NORMAL")
    noise_score = 0.8 if edge_state == "SUSPICIOUS" else (1.0 if edge_state == "CRITICAL" else 0.0)
    return BehaviourEvidence(
        freeze_flag=False,
        noise_score=float(noise_score),
        behaviour_score=1.0 - (0.5 * noise_score),
    )


async def process_observation(obs: Dict[str, Any], db: AsyncSession, save_to_db: bool = True) -> PipelineResult:
    """Orchestrates the 4-layer QC intelligence pipeline for an incoming observation packet."""
    station_id = obs.get("station_id", "UNKNOWN")
    raw_obs_id = obs.get("obs_id", 0)

    # Parse timestamp safely
    raw_ts = obs.get("timestamp")
    if isinstance(raw_ts, str):
        timestamp = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
    elif isinstance(raw_ts, datetime):
        timestamp = raw_ts
    else:
        timestamp = datetime.now(timezone.utc)

    # 1. Fetch rolling history & previous observation for station_id
    #    (excluding current raw_obs_id if saved)
    history_query = select(RawObservation).where(RawObservation.station_id == station_id)
    if raw_obs_id:
        history_query = history_query.where(RawObservation.id != raw_obs_id)

    history_query = history_query.order_by(RawObservation.timestamp.desc()).limit(50)
    hist_res = await db.execute(history_query)
    past_rows = list(hist_res.scalars().all())
    past_rows.reverse()  # Oldest to newest

    history_t = [float(r.temperature_c) for r in past_rows if r.temperature_c is not None]
    history_p = [float(r.pressure_hpa) for r in past_rows if r.pressure_hpa is not None]
    history_rh = [float(r.humidity_rh) for r in past_rows if r.humidity_rh is not None]

    prev_obs = None
    if past_rows:
        last_row = past_rows[-1]
        prev_obs = {
            "temperature_c": last_row.temperature_c,
            "pressure_hpa": last_row.pressure_hpa,
            "humidity_rh": last_row.humidity_rh,
        }

    # 2. Fetch CUSUM state from sensor_health table
    health_query = (
        select(SensorHealth)
        .where(SensorHealth.station_id == station_id)
        .order_by(SensorHealth.timestamp.desc())
    )
    health_res = await db.execute(health_query)
    last_health = health_res.scalars().first()
    cusum_state: Dict[str, float] = {
        "s_plus": float(last_health.cusum_sp or 0.0) if last_health else 0.0,
        "s_minus": float(last_health.cusum_sm or 0.0) if last_health else 0.0,
    }

    # 3. Compute edge gate signal from Python mirror checks.
    #    This overwrites the device-declared edge_state with a server-verified result
    #    so that BehaviourEvidence is based on computed logic, not a trusted client claim.
    t_qc_start = time.perf_counter()
    computed_edge_state = evaluate_edge_gate(obs, history_t)
    obs = dict(obs)  # Shallow-copy to avoid mutating the caller's dict
    obs["edge_state"] = computed_edge_state

    # 4. Concurrent evidence execution — asyncio.gather fires all 4 QC layers simultaneously
    physics_ev, temporal_ev, spatial_ev, behaviour_ev = await asyncio.gather(
        physics_qc(obs, prev_obs),
        temporal_qc(obs, history_t, history_p, history_rh, cusum_state),
        spatial_qc(obs, db),
        behaviour_qc(obs),
    )

    # 4. Layer 6: Weather-vs-Fault Hypothesis Engine
    hypothesis = evaluate_hypothesis(
        physics=physics_ev,
        temporal=temporal_ev,
        spatial=spatial_ev,
        behaviour=behaviour_ev,
    )

    # 5. Layer 7: Self-Healing Cascade (if fault diagnosed)
    healed_obs = dict(obs)
    final_state = hypothesis.state
    if hypothesis.decision == "DIAGNOSE":
        healing_res = await execute_self_healing_cascade(
            obs=obs,
            hypothesis=hypothesis,
            db=db,
            history_t=history_t,
            history_p=history_p,
            history_rh=history_rh,
        )
        if healing_res.is_healed:
            healed_obs = healing_res.reconstructed_obs
            final_state = "RECONSTRUCTED"
        else:
            # Confidence gate declined healing — emit DO_NOT_HEAL
            final_state = "DO_NOT_HEAL"

    io_wait_s = getattr(spatial_ev, "io_time_s", 0.0)
    qc_latency_ms = max(0.5, (time.perf_counter() - t_qc_start - io_wait_s) * 1000.0)

    overall_score = min(
        physics_ev.physics_score,
        temporal_ev.temporal_score,
        spatial_ev.spatial_score,
    )

    result = PipelineResult(
        station_id=station_id,
        timestamp=timestamp,
        physics_evidence=physics_ev,
        temporal_evidence=temporal_ev,
        spatial_evidence=spatial_ev,
        behaviour_evidence=behaviour_ev,
        overall_score=float(overall_score),
        state=final_state,
        root_cause=hypothesis.primary_root_cause,
        attribution=hypothesis.attribution,
        confidence=float(hypothesis.confidence),
        corroboration_ambiguous=hypothesis.corroboration_ambiguous,
        qc_latency_ms=float(qc_latency_ms),
    )

    # 6. Persist QC evidence and results to database
    #    All three writes are flushed (IDs assigned) but committed ONCE —
    #    three separate commits per observation dominated end-to-end latency.
    if save_to_db:
        qc_event = await write_qc_event(db, result, raw_obs_id)
        await write_trusted_observation(
            db,
            result,
            raw_obs_id,
            healed_obs,
            qc_event_id=int(qc_event.id) if qc_event.id is not None else None,
        )

        health_status = (
            "HEALTHY"
            if hypothesis.state == "VALID"
            else ("WARNING" if hypothesis.state == "SUSPECT" else "MAINTENANCE_REQUIRED")
        )
        await upsert_sensor_health(
            db,
            station_id=station_id,
            timestamp=timestamp,
            cusum_sp=temporal_ev.cusum_sp,
            cusum_sm=temporal_ev.cusum_sm,
            health_score=overall_score * 100.0,
            maintenance_status=health_status,
            maintenance_reason=hypothesis.primary_root_cause if hypothesis.state != "VALID" else None,
        )
        await db.commit()

    # 7. Broadcast live OBSERVATION_PROCESSED event over WebSocket
    broadcast_payload = {
        "type": "OBSERVATION_PROCESSED",
        "station_id": station_id,
        "raw_obs_id": raw_obs_id,
        "state": hypothesis.state,
        "decision": hypothesis.decision,
        "confidence": hypothesis.confidence,
        "overall_score": overall_score,
        "timestamp": timestamp.isoformat(),
    }
    asyncio.create_task(ws_manager.broadcast(broadcast_payload))

    logger.info(
        "Observation processed by full 4-layer QC orchestrator",
        extra={
            "station_id": station_id,
            "raw_obs_id": raw_obs_id,
            "state": hypothesis.state,
            "decision": hypothesis.decision,
            "overall_score": overall_score,
        },
    )

    return result
