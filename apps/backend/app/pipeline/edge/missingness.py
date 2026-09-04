"""Feature B: Missingness check."""
def check_missingness(packet: dict) -> bool:
    return any(v is None for v in packet.values())
