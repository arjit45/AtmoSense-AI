"""Feature A: Physical range check."""
def check_range(val: float, min_val: float, max_val: float) -> bool:
    if val is None:
        return False
    return min_val <= val <= max_val
