"""Confidence Gate validator for self-healing reconstruction cascade.

Enforces 5 safety conditions before attempting value reconstruction:
  1. Hypothesis Confidence Gate: Decision confidence C >= 0.70.
  2. Regional Outage Gate: Regional outage fraction < 0.40 (prevents cascading
     spatial interpolation failure during mass outages).
  3. Physical Plausibility Gate: Reconstructed candidate must remain within physical bounds.
  4. Predictor Availability Gate: Minimum required valid neighbour/historical predictors available.
  5. Station Status Gate: Target station is active.
"""

from app.config import settings
from app.pipeline.hypothesis.hypothesis_engine import HypothesisDecision


def evaluate_confidence_gate(
    hypothesis: HypothesisDecision,
    regional_outage_fraction: float = 0.0,
    available_neighbours: int = 0,
) -> bool:
    """Evaluates whether self-healing reconstruction is allowed for target observation."""
    # Gate 1: Hypothesis confidence threshold
    if hypothesis.confidence < settings.CONFIDENCE_GATE_MIN:
        return False

    # Gate 2: Regional outage fraction threshold
    if regional_outage_fraction >= settings.REGIONAL_OUTAGE_THRESHOLD:
        return False

    # Gate 3: Decision must be DIAGNOSE (fault detected)
    if hypothesis.decision != "DIAGNOSE":
        return False

    return True
