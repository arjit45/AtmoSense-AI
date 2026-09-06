"""Unit tests for Leave-One-Out (LOO) counterfactual attribution."""
import pytest
from app.pipeline.results import PhysicsEvidence, TemporalEvidence, SpatialEvidence, BehaviourEvidence
from app.pipeline.explainability.counterfactual import compute_counterfactual_attribution
from app.pipeline.hypothesis.hypothesis_engine import evaluate_hypothesis


def test_counterfactual_attribution_healthy():
    """Verify healthy evidence returns equal attribution."""
    physics = PhysicsEvidence(is_valid=True, physics_score=1.0)
    temporal = TemporalEvidence(temporal_score=1.0)
    spatial = SpatialEvidence(spatial_score=1.0, neighbour_count=5)
    behaviour = BehaviourEvidence(behaviour_score=1.0)

    attribution = compute_counterfactual_attribution(physics, temporal, spatial, behaviour)
    assert sum(attribution.values()) == pytest.approx(1.0)
    assert attribution["physics"] == 0.25
    assert attribution["temporal"] == 0.25


def test_counterfactual_attribution_physics_violation():
    """Verify physical law violation attribute dominant weight to physics."""
    physics = PhysicsEvidence(is_valid=False, physics_score=0.0)
    temporal = TemporalEvidence(temporal_score=1.0)
    spatial = SpatialEvidence(spatial_score=1.0, neighbour_count=5)
    behaviour = BehaviourEvidence(behaviour_score=1.0)

    attribution = compute_counterfactual_attribution(physics, temporal, spatial, behaviour)
    assert sum(attribution.values()) == pytest.approx(1.0)
    assert attribution["physics"] > 0.5


def test_hypothesis_decision_includes_attribution():
    """Verify evaluate_hypothesis populates attribution dict."""
    physics = PhysicsEvidence(is_valid=True, physics_score=1.0)
    temporal = TemporalEvidence(persistence_score=0.9)  # Freeze
    spatial = SpatialEvidence(spatial_score=1.0, neighbour_count=5)
    behaviour = BehaviourEvidence(behaviour_score=1.0)

    decision = evaluate_hypothesis(physics, temporal, spatial, behaviour)
    assert "temporal" in decision.attribution
    assert decision.attribution["temporal"] > 0.0
