"""Adaptive transmission escalation policy (NORMAL / SUSPICIOUS / CRITICAL)."""
def determine_transmission_priority(edge_state: str, cusum_triggered: bool) -> str:
    if edge_state == "CRITICAL" or cusum_triggered:
        return "CRITICAL"
    elif edge_state == "SUSPICIOUS":
        return "SUSPICIOUS"
    return "NORMAL"
