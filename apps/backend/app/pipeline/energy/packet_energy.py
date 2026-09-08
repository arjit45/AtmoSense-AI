"""Layer 8: Energy Efficiency & Telemetry Engine - Transmission Energy Computation.

Calculates estimated transmission energy consumption based on packet size (in bytes)
and computes energy savings achieved via edge payload compaction.

Also provides fleet-level energy metrics derived from real observation data.
"""

from typing import Any, Dict

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.raw_observation import RawObservation

# Energy constants (in milliJoules per byte for typical Cellular LTE-M / LoRaWAN AWS transceiver)
JOULES_PER_BYTE_LTE = 0.0005  # 0.5 mJ per byte transmitted
JOULES_PER_BYTE_LORA = 0.0001  # 0.1 mJ per byte transmitted

HEARTBEAT_BYTE_SIZE = 64   # normal edge heartbeat
ESCALATED_BYTE_SIZE = 512   # anomaly/edge escalation packet


def calculate_transmission_energy(
    packet_size_bytes: int, transceiver_type: str = "LTE"
) -> Dict[str, float]:
    """Calculates transmission energy consumption in Joules for a telemetry packet."""
    energy_per_byte = (
        JOULES_PER_BYTE_LORA if transceiver_type.upper() == "LORA" else JOULES_PER_BYTE_LTE
    )
    raw_baseline_bytes = settings.ENERGY_BASELINE_PACKET_BYTES

    energy_joules = float(packet_size_bytes * energy_per_byte)
    baseline_energy_joules = float(raw_baseline_bytes * energy_per_byte)

    energy_saved_pct = max(
        0.0, float((1.0 - (packet_size_bytes / max(1, raw_baseline_bytes))) * 100.0)
    )

    return {
        "packet_size_bytes": float(packet_size_bytes),
        "energy_joules": energy_joules,
        "baseline_energy_joules": baseline_energy_joules,
        "energy_saved_pct": energy_saved_pct,
    }


async def get_fleet_energy_metrics(db: AsyncSession) -> Dict[str, Any]:
    """Compute fleet-wide energy metrics from actual observation data.

    Estimates transmission energy by assuming:
    - NORMAL edge_state observations = 64-byte heartbeats (idle)
    - SUSPICIOUS/CRITICAL edge_state observations = 512-byte escalations (anomaly alert)

    Savings = 1 - (estimated_actual / baseline) where baseline = total_obs * 512
    """

    # Total observations
    total_stmt = select(func.count(RawObservation.id))
    total_result = await db.execute(total_stmt)
    total_observations = total_result.scalar() or 0

    if total_observations == 0:
        return {
            "total_observations": 0,
            "heartbeat_packets": 0,
            "escalated_packets": 0,
            "estimated_transmitted_bytes": 0,
            "baseline_bytes": 0,
            "estimated_energy_joules": 0.0,
            "baseline_energy_joules": 0.0,
            "energy_savings_pct": 0.0,
        }

    # Count by edge_state
    normal_stmt = select(func.count(RawObservation.id)).where(
        RawObservation.edge_state == "NORMAL"
    )
    critical_stmt = select(func.count(RawObservation.id)).where(
        RawObservation.edge_state.in_(["SUSPICIOUS", "CRITICAL"])
    )

    normal_result = await db.execute(normal_stmt)
    critical_result = await db.execute(critical_stmt)

    heartbeat_count = normal_result.scalar() or 0
    escalated_count = critical_result.scalar() or 0

    # Estimate transmitted bytes
    estimated_transmitted_bytes = (
        heartbeat_count * HEARTBEAT_BYTE_SIZE + escalated_count * ESCALATED_BYTE_SIZE
    )
    baseline_bytes = total_observations * settings.ENERGY_BASELINE_PACKET_BYTES

    # Energy
    energy_per_byte_lte = JOULES_PER_BYTE_LTE
    estimated_energy_joules = float(estimated_transmitted_bytes * energy_per_byte_lte)
    baseline_energy_joules = float(baseline_bytes * energy_per_byte_lte)

    if baseline_bytes > 0:
        energy_savings_pct = float(
            (1.0 - (estimated_transmitted_bytes / baseline_bytes)) * 100.0
        )
    else:
        energy_savings_pct = 0.0

    return {
        "total_observations": total_observations,
        "heartbeat_packets": heartbeat_count,
        "escalated_packets": escalated_count,
        "estimated_transmitted_bytes": estimated_transmitted_bytes,
        "baseline_bytes": baseline_bytes,
        "estimated_energy_joules": round(estimated_energy_joules, 6),
        "baseline_energy_joules": round(baseline_energy_joules, 6),
        "energy_savings_pct": round(energy_savings_pct, 2),
        "transmission_reduction_pct": round(
            float((1.0 - (estimated_transmitted_bytes / max(1, baseline_bytes))) * 100.0), 2
        ),
    }
