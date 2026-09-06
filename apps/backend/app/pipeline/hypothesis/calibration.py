"""Platt scaling probability calibration for hypothesis confidence.

Maps raw evidence scores (W, F) to calibrated posterior probabilities:
  P(FAULT | Evidence) = 1 / (1 + exp(A * (F - W) + B))
"""
import math

# Default Platt scaling coefficients (calibrated on synthetic benchmark dataset)
DEFAULT_PLATT_A = -2.5
DEFAULT_PLATT_B = 0.0


def calibrate_confidence(
    w_score: float,
    f_score: float,
    a: float = DEFAULT_PLATT_A,
    b: float = DEFAULT_PLATT_B,
) -> float:
    """Calculates calibrated decision confidence score C in range [0.0, 1.0].

    High C indicates high certainty in the chosen state (PRESERVE or DIAGNOSE).
    """
    diff = f_score - w_score
    try:
        prob_fault = 1.0 / (1.0 + math.exp(a * diff + b))
    except OverflowError:
        prob_fault = 1.0 if (a * diff + b) < 0 else 0.0

    # Confidence is distance from maximum uncertainty (0.5)
    confidence = abs(prob_fault - 0.5) * 2.0
    return float(max(0.0, min(1.0, confidence)))
