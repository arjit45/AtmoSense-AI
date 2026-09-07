"""Evidence scoring routines for Weather vs Fault hypothesis evaluation.

Fuses evidence from physics, temporal, spatial, and behaviour layers into:
  - Weather Score W: Evidence supporting a genuine meteorological event (e.g., cold front, storm).
  - Fault Score F: Evidence supporting a sensor or communication hardware failure.

Fault-evidence terms (per PRD §8/§13/§16):
  - Robust z-score deviation (primary temporal evidence, spatially gated)
  - Persistence / freeze (3-reading rule)
  - CUSUM drift accumulation (primary change-point signal)
  - Discrete change-point detection (step shifts)
  - Cross-channel thermodynamic incoherence (uncoupled single-channel jump)
  - Physics hard-constraint violation
  - Spatial disagreement with trusted neighbours
  - Behavioural noise

SPATIAL GATING (EWPR protection):
    The z-score, cross-channel incoherence and change-point terms describe
    *temporal* abnormality, which is shared by genuine extreme weather. They are
    therefore only given full weight when the reading ALSO disagrees with the
    trusted-neighbour spatial field (spatial_score < corroboration threshold).
    When neighbours corroborate the reading, these terms are damped to a small
    fraction of their weight, so a spatially coherent cold front is PRESERVEd
    while an isolated single-station fault is caught on its first samples.
"""

from typing import Tuple

from app.config import settings
from app.pipeline.results import (
    BehaviourEvidence,
    PhysicsEvidence,
    SpatialEvidence,
    TemporalEvidence,
)


def _z_fault_term(z_score: float) -> float:
    """Ramps from 0 at FAULT_Z_ONSET to 1 at FAULT_Z_ONSET + FAULT_Z_SPAN."""
    onset = settings.FAULT_Z_ONSET
    span = max(1e-6, settings.FAULT_Z_SPAN)
    return min(1.0, max(0.0, (abs(z_score) - onset) / span))


def _coherence_fault_term(temporal: TemporalEvidence) -> float:
    """Uncoupled single-channel jump: low cross-channel coherence combined with
    an actual temporal deviation (PRD §8 — a channel misbehaving alone while the
    others remain coherent is fault evidence, not weather evidence)."""
    if temporal.cross_channel_coherence >= 0.5:
        return 0.0
    deviating = abs(temporal.z_score) > settings.FAULT_Z_ONSET or bool(
        getattr(temporal, "change_point_detected", False)
    )
    if not deviating:
        return 0.0
    return min(1.0, (0.5 - temporal.cross_channel_coherence) / 0.5)


def _change_point_fault_term(temporal: TemporalEvidence) -> float:
    """Discrete step-shift detection on the temporal window."""
    if not getattr(temporal, "change_point_detected", False):
        return 0.0
    magnitude = float(getattr(temporal, "change_point_magnitude", 0.0) or 0.0)
    # Saturate at a 5°C level shift; smaller detected shifts contribute proportionally
    return min(1.0, magnitude / 5.0) if magnitude > 0 else 0.5


def calculate_evidence_scores(
    physics: PhysicsEvidence,
    temporal: TemporalEvidence,
    spatial: SpatialEvidence,
    behaviour: BehaviourEvidence,
    regional_outage_bias: float = 0.0,
) -> Tuple[float, float]:
    """Calculates Weather Evidence Score (W) and Fault Evidence Score (F).

    Returns:
        Tuple[float, float]: (W, F) raw scores.
    """
    # 1. Physics Evidence contribution
    # Hard physical law violation strongly implies FAULT unless spatial corroboration is high
    physics_fault = 1.0 - physics.physics_score if not physics.is_valid else 0.0

    # 2. Temporal Evidence contribution
    # High persistence (frozen value) or CUSUM drift strongly implies FAULT
    temporal_fault = max(
        temporal.persistence_score if temporal.persistence_score > 0.8 else 0.0,
        1.0 if (temporal.cusum_sp > 5.0 or temporal.cusum_sm > 5.0) else 0.0,
    )
    temporal_weather = (
        temporal.cross_channel_coherence
    )  # High cross-channel coherence supports WEATHER

    # 3. Spatial Evidence contribution
    # High spatial residual (disagrees with neighbours) supports FAULT
    # High spatial score (agrees with neighbours) supports WEATHER
    spatial_weather = spatial.spatial_score
    spatial_fault = 1.0 - spatial.spatial_score if spatial.neighbour_count > 0 else 0.0

    # 4. Behaviour Evidence contribution
    behaviour_fault = behaviour.noise_score if behaviour.noise_score > 0.7 else 0.0

    # 5. Spatially-gated temporal-abnormality terms (z-score, incoherence,
    #    change-point). Full weight only when the reading disagrees with the
    #    trusted-neighbour field; damped when neighbours corroborate so genuine
    #    extreme weather is preserved (EWPR protection).
    corroborated = (
        spatial.neighbour_count > 0
        and spatial.spatial_score >= settings.SPATIAL_CORROBORATION_THRESHOLD
    )
    gating = (
        settings.SPATIAL_GATED_FAULT_DAMPING if corroborated else 1.0
    )
    z_term = _z_fault_term(temporal.z_score) * gating
    coherence_term = _coherence_fault_term(temporal) * gating
    change_point_term = _change_point_fault_term(temporal) * gating

    # 6. Weighted evidence aggregation
    # Weather Score W: Spatial agreement + Cross-channel coherence - Regional outage bias
    w_raw = (0.6 * spatial_weather) + (0.4 * temporal_weather) - (0.3 * regional_outage_bias)

    # Fault Score F: Physics violation + Temporal freeze/drift + Spatial disagreement
    #                + Noise + spatially-gated z/incoherence/change-point terms
    f_raw = (
        (settings.FAULT_WEIGHT_PHYSICS * physics_fault)
        + (settings.FAULT_WEIGHT_TEMPORAL * temporal_fault)
        + (settings.FAULT_WEIGHT_SPATIAL * spatial_fault)
        + (settings.FAULT_WEIGHT_BEHAVIOUR * behaviour_fault)
        + (settings.FAULT_WEIGHT_Z * z_term)
        + (settings.FAULT_WEIGHT_COHERENCE * coherence_term)
        + (settings.FAULT_WEIGHT_CHANGE_POINT * change_point_term)
    )

    # Normalize to non-negative
    W = max(0.0, w_raw)
    F = max(0.0, f_raw)

    return W, F
