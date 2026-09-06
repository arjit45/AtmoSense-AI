"""Evidence scoring routines for Weather vs Fault hypothesis evaluation.

Fuses evidence from physics, temporal, spatial, and behaviour layers into:
  - Weather Score W: Evidence supporting a genuine meteorological event (e.g., cold front, storm).
  - Fault Score F: Evidence supporting a sensor or communication hardware failure.
"""

from typing import Tuple

from app.pipeline.results import (
    BehaviourEvidence,
    PhysicsEvidence,
    SpatialEvidence,
    TemporalEvidence,
)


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

    # 5. Weighted evidence aggregation
    # Weather Score W: Spatial agreement + Cross-channel coherence - Regional outage bias
    w_raw = (0.6 * spatial_weather) + (0.4 * temporal_weather) - (0.3 * regional_outage_bias)

    # Fault Score F: Physics violation + Temporal freeze/drift + Spatial disagreement + Noise
    f_raw = (
        (0.35 * physics_fault)
        + (0.35 * temporal_fault)
        + (0.20 * spatial_fault)
        + (0.10 * behaviour_fault)
    )

    # Normalize to non-negative
    W = max(0.0, w_raw)
    F = max(0.0, f_raw)

    return W, F
