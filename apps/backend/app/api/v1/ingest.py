"""Layer 0 ingestion endpoint — receives sensor observations from ESP32 devices."""
import logging

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.api_key import verify_api_key
from app.dependencies import get_db
from app.pipeline.ingestion.raw_store import store_raw_observation
from app.pipeline.ingestion.schema_validator import PacketSchema
from app.workers.qc_dispatcher import qc_dispatcher

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Ingest sensor observation from ESP32 device",
    response_description="Observation accepted for processing",
)
async def ingest_observation(
    packet: PacketSchema,
    station_id: str = Depends(verify_api_key),
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    """
    Receives a sensor observation packet from an authenticated ESP32 device.

    Flow (PRD Section 3 + Architecture Tier 2):
    1. API key verified → station_id extracted (auth layer)
    2. Pydantic strict validation → malformed packets return 422, never stored
    3. Raw observation written to DB (append-only, immutable)
    4. SUSPICIOUS/CRITICAL packets dispatched to QC worker queue
    5. Return 202 Accepted immediately (async processing)
    """
    # Build the DB row dict — station_id comes from the verified token, not the body
    observation_data = packet.model_dump()
    observation_data["station_id"] = station_id

    # Store immutably — Layer 0 contract: raw data is NEVER overwritten
    raw_obs = await store_raw_observation(db, observation_data)

    logger.info(
        "Ingested observation",
        extra={
            "station_id": station_id,
            "obs_id": raw_obs.id,
            "edge_state": packet.edge_state,
        },
    )

    # NORMAL observations are already triaged at the edge — skip central QC
    # SUSPICIOUS / CRITICAL are queued for the QC worker pool
    if packet.edge_state in ("SUSPICIOUS", "CRITICAL"):
        queue_item = {
            "obs_id": raw_obs.id,
            "station_id": station_id,
            "edge_state": packet.edge_state,
            **packet.model_dump(),
        }
        await qc_dispatcher.put(packet.edge_state, queue_item)
        logger.info(
            "Dispatched to QC queue",
            extra={"station_id": station_id, "lane": packet.edge_state},
        )

    return JSONResponse(
        status_code=status.HTTP_202_ACCEPTED,
        content={
            "status": "accepted",
            "obs_id": raw_obs.id,
            "station_id": station_id,
            "edge_state": packet.edge_state,
        },
    )

