"""Layer 8: Energy Efficiency & Telemetry Engine - Transmission Energy Computation.

Calculates estimated transmission energy consumption based on packet size (in bytes)
and computes energy savings achieved via edge payload compaction.
"""

from typing import Dict

from app.config import settings

# Energy constants (in milliJoules per byte for typical Cellular LTE-M / LoRaWAN AWS transceiver)
JOULES_PER_BYTE_LTE = 0.0005  # 0.5 mJ per byte transmitted
JOULES_PER_BYTE_LORA = 0.0001  # 0.1 mJ per byte transmitted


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
