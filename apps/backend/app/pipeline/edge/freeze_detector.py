"""Feature G: Sensor freeze / stuck value detector."""
def is_frozen(buffer: list, min_var: float = 1e-6) -> bool:
    if len(buffer) < 5:
        return False
    return max(buffer) - min(buffer) < min_var
