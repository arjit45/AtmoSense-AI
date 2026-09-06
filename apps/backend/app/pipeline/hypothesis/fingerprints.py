"""Rule-based fault fingerprint matching (spike / freeze / drift / noise).

Used as a fallback when the ML model is unavailable, and as a cross-check
to log disagreements between rule-based and ML classifications.

Checks are applied in order of specificity; first match wins.
"""
from typing import Any, Dict


def match_fingerprint(evidence: Dict[str, Any]) -> str:
    """Match the dominant fault fingerprint from evidence scores.

    Args:
        evidence: dict with keys:
            persistence_score   (float, 0–1)
            cusum_sp            (float)
            cusum_sm            (float)
            z_score             (float)
            noise_score         (float, 0–1)

    Returns:
        One of "FREEZE" | "DRIFT" | "SPIKE" | "NOISE" | "UNKNOWN"
    """
    persistence = float(evidence.get("persistence_score", 0.0))
    cusum_sp    = float(evidence.get("cusum_sp", 0.0))
    cusum_sm    = float(evidence.get("cusum_sm", 0.0))
    z_score     = float(evidence.get("z_score", 0.0))
    noise_score = float(evidence.get("noise_score", 0.0))

    # Freeze: value has not changed for several readings
    if persistence >= 0.6:
        return "FREEZE"

    # Drift: CUSUM has accumulated beyond decision threshold
    if cusum_sp > 5.0 or cusum_sm > 5.0:
        return "DRIFT"

    # Spike: large instantaneous z-score
    if z_score > 4.0:
        return "SPIKE"

    # Noise: high behaviour noise score, moderate z-score
    if noise_score > 0.7:
        return "NOISE"

    return "UNKNOWN"
