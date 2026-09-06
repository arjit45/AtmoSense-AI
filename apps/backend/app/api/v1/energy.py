"""Energy Telemetry & Adaptive Sampling API Endpoints.

Provides telemetry energy metrics calculation and adaptive sampling recommendations.
"""
from typing import Any, Dict

from fastapi import APIRouter, Depends, Query

from app.auth.jwt import require_role
from app.pipeline.energy.adaptive_sampling import recommend_adaptive_sampling_interval
from app.pipeline.energy.packet_energy import calculate_transmission_energy

router = APIRouter()


@router.get("/metrics", response_model=Dict[str, Any])
async def get_energy_metrics(
    packet_size_bytes: int = Query(256, ge=1, le=4096),
    transceiver_type: str = Query("LTE", pattern="^(LTE|LORA)$"),
    current_user: Dict[str, Any] = Depends(require_role("viewer")),
) -> Dict[str, Any]:
    """Calculates transmission energy consumption and edge compaction savings."""
    return calculate_transmission_energy(packet_size_bytes, transceiver_type)


@router.get("/adaptive-sampling", response_model=Dict[str, Any])
async def get_adaptive_sampling_recommendation(
    battery_pct: float = Query(100.0, ge=0.0, le=100.0),
    volatility_score: float = Query(0.0, ge=0.0, le=1.0),
    is_fault: bool = Query(False),
    current_user: Dict[str, Any] = Depends(require_role("viewer")),
) -> Dict[str, Any]:
    """Returns recommended sampling interval for AWS node."""
    return recommend_adaptive_sampling_interval(battery_pct, volatility_score, is_fault)
