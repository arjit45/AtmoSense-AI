"""Feature B: Missingness check."""
from typing import Any, Dict


def check_missingness(packet: Dict[str, Any]) -> bool:
    return any(v is None for v in packet.values())
