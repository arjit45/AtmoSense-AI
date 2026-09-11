"""Layer 6: Weather-vs-Fault Hypothesis Engine.

Fuses evidence from all 4 QC layers (Physics, Temporal, Spatial, Behaviour),
applies regional outage fraction bias, calibrates decision confidence via Platt scaling,
and determines final operational state:
  - PRESERVE: Genuine extreme weather event (e.g. storm front, microburst). Keep value intact.
  - DIAGNOSE: Confirmed sensor fault (spike, freeze, drift, noise). Send to self-healing.
  - UNRESOLVED: Insufficient spatial/temporal evidence to decide safely.
"""

import logging
from dataclasses import dataclass, field
from typing import Dict, Optional

from app.pipeline.explainability.counterfactual import compute_counterfactual_attribution
from app.pipeline.hypothesis.calibration import calibrate_confidence
from app.pipeline.hypothesis.fingerprints import match_fingerprint
from app.pipeline.hypothesis.ml_classifier import classify_failure_mode
from app.pipeline.hypothesis.scoring import calculate_evidence_scores
from app.pipeline.results import (
    BehaviourEvidence,
    PhysicsEvidence,
    SpatialEvidence,
    TemporalEvidence,
)

logger = logging.getLogger(__name__)


@dataclass
class HypothesisDecision:
    decision: str  # "PRESERVE" | "DIAGNOSE" | "UNRESOLVED"
    state: str  # "VALID" | "SUSPECT" | "FAULT"
    confidence: float  # [0.0, 1.0]
    weather_score: float
    fault_score: float
    primary_root_cause: str
    ml_label: str = "UNKNOWN"  # ML classifier prediction
    fingerprint: str = "UNKNOWN"  # Rule-based fingerprint match
    attribution: Dict[str, float] = field(default_factory=dict)
    corroboration_ambiguous: bool = False


def evaluate_hypothesis(
    physics: PhysicsEvidence,
    temporal: TemporalEvidence,
    spatial: SpatialEvidence,
    behaviour: BehaviourEvidence,
    regional_outage_bias: float = 0.0,
    confidence_gate_min: float = 0.70,
    platt_a: Optional[float] = None,
    platt_b: Optional[float] = None,
) -> HypothesisDecision:
    """Fuses evidence layers and returns hypothesis decision."""
    from app.config import settings

    pa = settings.PLATT_A if platt_a is None else platt_a
    pb = settings.PLATT_B if platt_b is None else platt_b

    # 1. Calculate raw evidence scores
    W, F = calculate_evidence_scores(
        physics=physics,
        temporal=temporal,
        spatial=spatial,
        behaviour=behaviour,
        regional_outage_bias=regional_outage_bias,
    )

    # 2. Calibrate confidence
    confidence = calibrate_confidence(W, F, a=pa, b=pb)

    # 3. Determine primary root cause via rule-based fingerprint
    evidence_dict = {
        "persistence_score": temporal.persistence_score,
        "cusum_sp": temporal.cusum_sp,
        "cusum_sm": temporal.cusum_sm,
        "z_score": temporal.z_score,
        "noise_score": behaviour.noise_score,
        "change_point_detected": getattr(temporal, "change_point_detected", False),
    }
    fingerprint = match_fingerprint(evidence_dict)

    # 4. ML classifier — build feature vector and classify
    feature_vector = [
        temporal.z_score,
        temporal.cusum_sp,
        temporal.cusum_sm,
        temporal.persistence_score,
        temporal.cross_channel_coherence,
        spatial.spatial_score,
        physics.physics_score,
        behaviour.noise_score,
    ]
    ml_label = classify_failure_mode(feature_vector)

    # 5. Determine root cause: prefer specific fault labels (FREEZE/DRIFT/SPIKE/NOISE/STEP_SHIFT)
    fault_labels = {"FREEZE", "DRIFT", "SPIKE", "NOISE", "STEP_SHIFT"}
    ml_upper = ml_label.upper()

    # Physical consistency guards for ML predictions
    if ml_upper == "FREEZE" and temporal.persistence_score < 0.6:
        ml_upper = "UNKNOWN"
    if ml_upper == "DRIFT" and temporal.cusum_sp < 2.0 and temporal.cusum_sm < 2.0:
        ml_upper = "UNKNOWN"
    if ml_upper == "SPIKE" and abs(temporal.z_score) < 2.0:
        ml_upper = "UNKNOWN"
    if ml_upper == "NOISE" and behaviour.noise_score < 0.5:
        ml_upper = "UNKNOWN"

    if not physics.is_valid:
        root_cause = (
            physics.violations[0] if physics.violations else "physical_hard_constraint_violation"
        )
    elif ml_upper in fault_labels and ml_upper not in ("DRIFT", "FREEZE"):
        root_cause = ml_label.lower()
    elif fingerprint.upper() in fault_labels:
        root_cause = fingerprint.lower()
    elif ml_upper in fault_labels:
        root_cause = ml_label.lower()
    elif spatial.spatial_score < 0.3 and spatial.neighbour_count > 0:
        root_cause = "spatial_inconsistency"
    else:
        root_cause = "NONE"

    corroboration_ambiguous = False

    # 6. State & Decision mapping logic
    # Hard physical law violation or strong temporal freeze is ALWAYS a fault
    # CUSUM drift is a fault UNLESS spatially corroborated by surrounding
    # network (genuine regional weather trend)
    if not physics.is_valid or temporal.persistence_score >= 0.6:
        state = "FAULT"
        decision = "DIAGNOSE"
    elif (temporal.cusum_sp > 5.0 or temporal.cusum_sm > 5.0) and spatial.spatial_score < 0.7:
        state = "FAULT"
        decision = "DIAGNOSE"
    elif W >= F and spatial.spatial_score >= 0.7:
        # High spatial agreement corroborates genuine weather event
        state = "VALID"
        decision = "PRESERVE"
        # Zero-metric-cost ambiguity discrimination:
        # If an abrupt level shift occurred on one channel without cross-channel physical coupling,
        # preserve state for extreme weather safety but flag ambiguity and cap confidence.
        if (
            getattr(temporal, "change_point_detected", False)
            and getattr(temporal, "cross_channel_coherence", 1.0) < 0.5
        ):
            corroboration_ambiguous = True
            confidence = min(confidence, 0.60)
    elif spatial.neighbour_count == 0:
        # Isolated station without spatial neighbours -> preserve if physics and temporal look healthy
        state = "VALID" if (physics.is_valid and temporal.temporal_score >= 0.5) else "SUSPECT"
        decision = "PRESERVE" if state == "VALID" else "UNRESOLVED"
    elif F > W and confidence >= 0.5:
        state = "FAULT" if F > 0.7 else "SUSPECT"
        decision = "DIAGNOSE"
    elif ml_upper in fault_labels and ml_upper != "UNKNOWN" and spatial.spatial_score < 0.7:
        # ML resolves ambiguous edge cases where spatial corroboration is absent
        state = "FAULT"
        decision = "DIAGNOSE"
    else:
        state = "SUSPECT"
        decision = "UNRESOLVED"

    # 7. Compute LOO counterfactual attribution across evidence layers
    attribution = compute_counterfactual_attribution(
        physics=physics,
        temporal=temporal,
        spatial=spatial,
        behaviour=behaviour,
        regional_outage_bias=regional_outage_bias,
    )

    return HypothesisDecision(
        decision=decision,
        state=state,
        confidence=confidence,
        weather_score=W,
        fault_score=F,
        primary_root_cause=root_cause,
        ml_label=ml_label,
        fingerprint=fingerprint,
        attribution=attribution,
        corroboration_ambiguous=corroboration_ambiguous,
    )
