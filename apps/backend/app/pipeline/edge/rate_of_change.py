"""Feature C: Rate of change check."""
def check_rate_of_change(val_current: float, val_prev: float, dt_seconds: float) -> float:
    if val_current is None or val_prev is None or dt_seconds <= 0:
        return 0.0
    return abs(val_current - val_prev) / dt_seconds
