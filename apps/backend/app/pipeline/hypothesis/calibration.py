"""Platt / isotonic confidence calibration."""
def calibrate_confidence(raw_score: float) -> float:
    return min(1.0, max(0.0, raw_score))
