"""Leave-one-evidence-family-out counterfactual attribution (never call SHAP)."""

import copy
from typing import Any, Dict, Optional, Union

from app.pipeline.hypothesis.scoring import calculate_evidence_scores
from app.pipeline.results import (
    BehaviourEvidence,
    PhysicsEvidence,
    SpatialEvidence,
    TemporalEvidence,
)


def compute_counterfactual_attribution(
    physics: Union[PhysicsEvidence, Dict[str, Any]],
    temporal: Optional[TemporalEvidence] = None,
    spatial: Optional[SpatialEvidence] = None,
    behaviour: Optional[BehaviourEvidence] = None,
    regional_outage_bias: float = 0.0,
) -> Dict[str, float]:
    """Computes Leave-One-Out (LOO) evidence family attribution fractions.

    Calculates the impact of removing fault signals from each layer independently.
    """
    # Backwards compatibility fallback if a dictionary was passed directly
    if isinstance(physics, dict):
        total_weight = sum(physics.values()) if physics else 1.0
        return {k: round(v / total_weight, 4) for k, v in physics.items()}

    if temporal is None or spatial is None or behaviour is None:
        return {"physics": 0.25, "temporal": 0.25, "spatial": 0.25, "behaviour": 0.25}

    _, f_base = calculate_evidence_scores(
        physics, temporal, spatial, behaviour, regional_outage_bias
    )

    # 1. Physics LOO (replace with healthy physics evidence)
    phys_loo = copy.copy(physics)
    phys_loo.is_valid = True
    phys_loo.physics_score = 1.0
    _, f_phys = calculate_evidence_scores(
        phys_loo, temporal, spatial, behaviour, regional_outage_bias
    )
    delta_phys = max(0.0, f_base - f_phys)

    # 2. Temporal LOO (replace with healthy temporal evidence)
    temp_loo = copy.copy(temporal)
    temp_loo.persistence_score = 0.0
    temp_loo.cusum_sp = 0.0
    temp_loo.cusum_sm = 0.0
    temp_loo.z_score = 0.0
    temp_loo.change_point_detected = False
    temp_loo.change_point_magnitude = 0.0
    temp_loo.cross_channel_coherence = 1.0
    _, f_temp = calculate_evidence_scores(
        physics, temp_loo, spatial, behaviour, regional_outage_bias
    )
    delta_temp = max(0.0, f_base - f_temp)

    # 3. Spatial LOO (replace with perfect spatial evidence)
    spat_loo = copy.copy(spatial)
    spat_loo.spatial_score = 1.0
    _, f_spat = calculate_evidence_scores(
        physics, temporal, spat_loo, behaviour, regional_outage_bias
    )
    delta_spat = max(0.0, f_base - f_spat)

    # 4. Behaviour LOO (replace with zero noise)
    behav_loo = copy.copy(behaviour)
    behav_loo.noise_score = 0.0
    _, f_behav = calculate_evidence_scores(
        physics, temporal, spatial, behav_loo, regional_outage_bias
    )
    delta_behav = max(0.0, f_base - f_behav)

    deltas = {
        "physics": delta_phys,
        "temporal": delta_temp,
        "spatial": delta_spat,
        "behaviour": delta_behav,
    }

    total_delta = sum(deltas.values())
    if total_delta > 1e-6:
        return {k: round(v / total_delta, 4) for k, v in deltas.items()}
    else:
        return {"physics": 0.25, "temporal": 0.25, "spatial": 0.25, "behaviour": 0.25}
