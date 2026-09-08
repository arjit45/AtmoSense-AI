"""Energy Telemetry & Adaptive Sampling API Endpoints.

Provides telemetry energy metrics calculation and adaptive sampling recommendations.
"""
from typing import Any, Dict

from fastapi import APIRouter, Depends

from app.auth.jwt import get_db_session, require_role
from app.pipeline.energy.adaptive_sampling import recommend_adaptive_sampling_interval
from app.pipeline.energy.packet_energy import (
    calculate_transmission_energy,
    get_fleet_energy_metrics,
)

router = APIRouter()


@router.get("/metrics", response_model=Dict[str, Any])
async def get_energy_metrics(
    packet_size_bytes: int = 256,  # default for per-packet calculation
    transceiver_type: str = "LTE",
    current_user: Dict[str, Any] = Depends(require_role("viewer")),
    db_session = Depends(get_db_session),
) -> Dict[str, Any]:
    """Returns fleet-wide energy metrics from actual observation data,
    plus per-packet energy calculation for the given packet size.
    """
    # Fleet-level real metrics from DB
    fleet_metrics = await get_fleet_energy_metrics(db_session)

    # Per-packet calculation (for showing single-packet energy)
    pkt_energy = calculate_transmission_energy(packet_size_bytes, transceiver_type)

    return {
        **fleet_metrics,
        # Per-packet detail (shown in the dashboard card)
        "packet_size_bytes_single": pkt_energy["packet_size_bytes"],
        "energy_joules_single": pkt_energy["energy_joules"],
        "baseline_energy_joules_single": pkt_energy["baseline_energy_joules"],
        "energy_saved_pct_single": pkt_energy["energy_saved_pct"],
    }


@router.get("/adaptive-sampling", response_model=Dict[str, Any])
async def get_adaptive_sampling_recommendation(
    battery_pct: float = 100.0,
    volatility_score: float = 0.0,
    is_fault: bool = False,
    current_user: Dict[str, Any] = Depends(require_role("viewer")),
) -> Dict[str, Any]:
    """Returns recommended sampling interval for AWS node."""
    return recommend_adaptive_sampling_interval(battery_pct, volatility_score, is_fault)
