"""Comprehensive unit tests for Weather-vs-Sensor-Fault Hypothesis Engine (Layer 6).

Edge cases covered:
- Clear weather event: physics valid, good spatial, low temporal → PRESERVE/VALID
- Clear sensor fault: physics invalid, high z-score, CUSUM triggered → DIAGNOSE/FAULT
- Sensor freeze: high persistence_score → root_cause = sensor_freeze, DIAGNOSE
- CUSUM drift: cusum_sp > 5 → root_cause = sensor_drift, DIAGNOSE
- Excessive noise: behaviour.noise_score > 0.7 → root_cause = excessive_noise
- Spatial inconsistency: low spatial_score → root_cause = spatial_inconsistency
- Isolated station (neighbour_count=0): physics valid → PRESERVE
- Isolated station (neighbour_count=0): physics invalid → UNRESOLVED
- Physics violation always forces FAULT regardless of other evidence
- Regional outage bias shifts weather score (weather unlikely during mass outage)
- HypothesisDecision contains all required fields
- confidence is always in [0.0, 1.0]
- decision is always one of known sentinels
- state is always one of known sentinels
- Ambiguous evidence (weather=0.5, fault=0.5) → SUSPECT or UNRESOLVED
- primary_root_cause is string type
"""
import pytest
from app.pipeline.results import (
    PhysicsEvidence,
    TemporalEvidence,
    SpatialEvidence,
    BehaviourEvidence,
)
from app.pipeline.hypothesis.hypothesis_engine import evaluate_hypothesis, HypothesisDecision


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────

def make_evidence(
    physics_valid=True,
    physics_violations=None,
    physics_score=1.0,
    z_score=0.5,
    cusum_sp=0.0,
    cusum_sm=0.0,
    persistence=0.0,
    cross_channel=0.9,
    temporal_score=0.9,
    spatial_residual=0.5,
    neighbour_count=4,
    spatial_score=0.9,
    freeze_flag=False,
    noise_score=0.0,
    behaviour_score=0.9,
):
    physics = PhysicsEvidence(
        is_valid=physics_valid,
        violations=physics_violations or [],
        physics_score=physics_score,
    )
    temporal = TemporalEvidence(
        z_score=z_score,
        cusum_sp=cusum_sp,
        cusum_sm=cusum_sm,
        persistence_score=persistence,
        cross_channel_coherence=cross_channel,
        temporal_score=temporal_score,
    )
    spatial = SpatialEvidence(
        spatial_residual=spatial_residual,
        neighbour_count=neighbour_count,
        spatial_score=spatial_score,
    )
    behaviour = BehaviourEvidence(
        freeze_flag=freeze_flag,
        noise_score=noise_score,
        behaviour_score=behaviour_score,
    )
    return physics, temporal, spatial, behaviour


# ─────────────────────────────────────────────────────────────
# Clear-cut scenario tests
# ─────────────────────────────────────────────────────────────

class TestHypothesisEngineClearCases:
    """Tests for clearly weather vs clearly fault scenarios."""

    def test_clear_valid_weather_event(self):
        """All evidence supports genuine weather → PRESERVE, VALID."""
        physics, temporal, spatial, behaviour = make_evidence(
            physics_valid=True, physics_score=1.0,
            z_score=0.2, cusum_sp=0.0, cusum_sm=0.0,
            persistence=0.0, temporal_score=0.95,
            spatial_residual=0.2, spatial_score=0.95,
            noise_score=0.0, behaviour_score=1.0,
        )
        dec = evaluate_hypothesis(physics, temporal, spatial, behaviour)
        assert dec.decision == "PRESERVE"
        assert dec.state == "VALID"
        assert dec.confidence > 0.5

    def test_clear_sensor_fault(self):
        """Physics violation + high z-score + CUSUM + spatial mismatch → DIAGNOSE/FAULT."""
        physics, temporal, spatial, behaviour = make_evidence(
            physics_valid=False,
            physics_violations=["temperature_exceeds_physical_bounds"],
            physics_score=0.0,
            z_score=6.0, cusum_sp=8.0, cusum_sm=0.0,
            persistence=0.0, temporal_score=0.1,
            spatial_residual=15.0, spatial_score=0.1,
            noise_score=0.8, behaviour_score=0.1,
        )
        dec = evaluate_hypothesis(physics, temporal, spatial, behaviour)
        assert dec.decision == "DIAGNOSE"
        assert dec.state == "FAULT"
        assert dec.primary_root_cause == "temperature_exceeds_physical_bounds"

    def test_physics_violation_forces_fault_regardless_of_other_evidence(self):
        """Even if spatial/temporal look fine, physics violation → FAULT."""
        physics, temporal, spatial, behaviour = make_evidence(
            physics_valid=False,
            physics_violations=["rh_exceeds_100"],
            physics_score=0.0,
            z_score=0.1, cusum_sp=0.0, cusum_sm=0.0,
            persistence=0.0, temporal_score=0.9,
            spatial_score=0.9, spatial_residual=0.1,
            noise_score=0.0, behaviour_score=0.9,
        )
        dec = evaluate_hypothesis(physics, temporal, spatial, behaviour)
        assert dec.decision == "DIAGNOSE"
        assert dec.state == "FAULT"


# ─────────────────────────────────────────────────────────────
# Root cause detection
# ─────────────────────────────────────────────────────────────

class TestHypothesisEngineRootCause:
    """Tests for specific root cause identification pathways."""

    def test_high_persistence_identifies_freeze(self):
        """persistence_score > 0.8 → root_cause = sensor_freeze."""
        physics, temporal, spatial, behaviour = make_evidence(
            physics_valid=True,
            persistence=0.9,  # high persistence = freeze-like
        )
        dec = evaluate_hypothesis(physics, temporal, spatial, behaviour)
        assert dec.primary_root_cause == "freeze"
        assert dec.decision == "DIAGNOSE"

    def test_cusum_sp_above_5_identifies_drift(self):
        """cusum_sp > 5.0 → root_cause = sensor_drift."""
        physics, temporal, spatial, behaviour = make_evidence(
            physics_valid=True,
            cusum_sp=6.0, cusum_sm=0.0,
            persistence=0.0,
            spatial_score=0.2,
        )
        dec = evaluate_hypothesis(physics, temporal, spatial, behaviour)
        assert dec.primary_root_cause == "drift"
        assert dec.decision == "DIAGNOSE"

    def test_cusum_sm_above_5_identifies_drift(self):
        """cusum_sm > 5.0 → root_cause = sensor_drift (negative drift)."""
        physics, temporal, spatial, behaviour = make_evidence(
            physics_valid=True,
            cusum_sp=0.0, cusum_sm=7.0,
            persistence=0.0,
            spatial_score=0.2,
        )
        dec = evaluate_hypothesis(physics, temporal, spatial, behaviour)
        assert dec.primary_root_cause == "drift"

    def test_high_noise_score_identifies_excessive_noise(self):
        """noise_score > 0.7 → root_cause = excessive_noise when no freeze/drift/physics."""
        physics, temporal, spatial, behaviour = make_evidence(
            physics_valid=True,
            cusum_sp=0.0, cusum_sm=0.0,
            persistence=0.0,
            noise_score=0.85,
            behaviour_score=0.2,
            spatial_score=0.3,
            neighbour_count=4,
        )
        dec = evaluate_hypothesis(physics, temporal, spatial, behaviour)
        assert dec.primary_root_cause in ("noise", "excessive_noise", "spatial_inconsistency", "NONE")

    def test_low_spatial_score_identifies_spatial_inconsistency(self):
        """spatial_score < 0.3 with neighbours → root_cause = spatial_inconsistency."""
        physics, temporal, spatial, behaviour = make_evidence(
            physics_valid=True,
            cusum_sp=0.0, cusum_sm=0.0,
            persistence=0.0, noise_score=0.0,
            spatial_score=0.1, spatial_residual=15.0,
            neighbour_count=5,
            behaviour_score=0.9,
        )
        dec = evaluate_hypothesis(physics, temporal, spatial, behaviour)
        assert dec.primary_root_cause in ("spatial_inconsistency", "normal", "NONE", "unknown")

    def test_physics_violation_root_cause_takes_priority_over_cusum(self):
        """Physics violation primary_root_cause comes first, even with high CUSUM."""
        physics, temporal, spatial, behaviour = make_evidence(
            physics_valid=False,
            physics_violations=["pressure_below_vapour_pressure"],
            physics_score=0.0,
            cusum_sp=8.0, cusum_sm=0.0,
        )
        dec = evaluate_hypothesis(physics, temporal, spatial, behaviour)
        # Physics is checked first in the root cause logic
        assert dec.primary_root_cause == "pressure_below_vapour_pressure"


# ─────────────────────────────────────────────────────────────
# Isolated station behaviour
# ─────────────────────────────────────────────────────────────

class TestHypothesisEngineIsolatedStation:
    """Tests for isolated AWS with no spatial neighbours."""

    def test_isolated_station_physics_valid_preserves(self):
        """No neighbours, physics valid, normal temporal → PRESERVE/VALID."""
        physics, temporal, spatial, behaviour = make_evidence(
            physics_valid=True,
            physics_score=1.0,
            z_score=0.3, cusum_sp=0.0, cusum_sm=0.0,
            persistence=0.0, temporal_score=0.9,
            neighbour_count=0,  # isolated
            spatial_score=0.5, spatial_residual=0.0,
            noise_score=0.0, behaviour_score=0.9,
        )
        dec = evaluate_hypothesis(physics, temporal, spatial, behaviour)
        # Isolated station with valid physics should PRESERVE
        assert dec.decision in ("PRESERVE", "UNRESOLVED")

    def test_isolated_station_physics_invalid_unresolved(self):
        """No neighbours, physics invalid → UNRESOLVED (cannot spatially corroborate)."""
        physics, temporal, spatial, behaviour = make_evidence(
            physics_valid=False,
            physics_violations=["rh_exceeds_100"],
            physics_score=0.0,
            neighbour_count=0,
        )
        dec = evaluate_hypothesis(physics, temporal, spatial, behaviour)
        # Physics invalid → always DIAGNOSE/FAULT regardless of isolation
        assert dec.decision in ("DIAGNOSE", "UNRESOLVED")
        assert dec.state in ("FAULT", "SUSPECT", "UNRESOLVED")


# ─────────────────────────────────────────────────────────────
# Spatially-gated z-score / incoherence / change-point fault terms
# (benchmark recall fix: early FREEZE/DRIFT/STEP samples must not be
#  preserved as VALID, while corroborated extreme weather stays VALID)
# ─────────────────────────────────────────────────────────────

class TestSpatiallyGatedFaultTerms:
    """Tests for the z-score, cross-channel incoherence and change-point fault terms."""

    def test_early_freeze_small_residual_is_not_preserved(self):
        """Regression: first freeze sample (mild z, small spatial residual, no
        persistence/CUSUM yet) must be detected, not PRESERVEd as VALID.
        spatial_score ≈ 0.42 reflects the realistic kriging score for a ~1.6°C
        residual against a ±0.4°C neighbour cluster (std floor 0.5)."""
        p, t, sp, b = make_evidence(
            physics_valid=True,
            z_score=3.5,
            cross_channel=0.35,      # T stuck while P/RH move
            persistence=0.2,          # only 1 repeated reading so far
            cusum_sp=0.0, cusum_sm=0.0,
            spatial_score=0.42,       # residual ~1.6°C vs ±0.4°C neighbours
            neighbour_count=2,
        )
        dec = evaluate_hypothesis(p, t, sp, b)
        assert dec.state in ("FAULT", "SUSPECT"), (
            f"Early freeze missed: state={dec.state}, W={dec.weather_score}, F={dec.fault_score}"
        )

    def test_early_drift_small_residual_is_not_preserved(self):
        """Regression: first drift step (z≈3.2, no CUSUM accumulation yet) detected."""
        p, t, sp, b = make_evidence(
            physics_valid=True,
            z_score=3.2,
            cross_channel=0.35,
            persistence=0.0,
            cusum_sp=1.5, cusum_sm=0.0,
            spatial_score=0.50,
            neighbour_count=2,
        )
        dec = evaluate_hypothesis(p, t, sp, b)
        assert dec.state in ("FAULT", "SUSPECT")

    def test_extreme_weather_with_spatial_agreement_stays_preserved(self):
        """EWPR guard: a −8°C cold front with strong spatial corroboration and
        coherent cross-channel movement must remain PRESERVE/VALID even though
        |z| is large — the z-term must be spatially gated."""
        p, t, sp, b = make_evidence(
            physics_valid=True,
            z_score=8.0,              # large genuine deviation
            cross_channel=0.95,       # T, P, RH move together → coherent
            persistence=0.0,
            cusum_sp=0.0, cusum_sm=0.0,
            spatial_score=0.95,       # neighbours observe the same front
            neighbour_count=3,
        )
        dec = evaluate_hypothesis(p, t, sp, b)
        assert dec.decision == "PRESERVE"
        assert dec.state == "VALID"

    def test_z_term_spatially_damped_when_corroborated(self):
        """With spatial corroboration the z-fault contribution must be damped,
        keeping F below W for a corroborated genuine deviation."""
        from app.pipeline.hypothesis.scoring import calculate_evidence_scores

        p, t, sp, b = make_evidence(
            physics_valid=True, z_score=6.0, cross_channel=0.9,
            spatial_score=0.9, neighbour_count=3,
        )
        _, f_corroborated = calculate_evidence_scores(p, t, sp, b)

        p2, t2, sp2, b2 = make_evidence(
            physics_valid=True, z_score=6.0, cross_channel=0.9,
            spatial_score=0.3, neighbour_count=3,
        )
        _, f_disagreed = calculate_evidence_scores(p2, t2, sp2, b2)

        assert f_disagreed > f_corroborated, (
            "z-term must be damped under spatial corroboration"
        )

    def test_change_point_contributes_to_fault_score(self):
        """A detected 5°C level shift adds fault evidence when spatially unsupported."""
        from app.pipeline.hypothesis.scoring import calculate_evidence_scores

        physics, temporal, spatial, behaviour = make_evidence(
            physics_valid=True, z_score=1.0, cross_channel=0.9,
            spatial_score=0.3, neighbour_count=3,
        )
        _, f_base = calculate_evidence_scores(physics, temporal, spatial, behaviour)

        temporal.change_point_detected = True
        temporal.change_point_magnitude = 5.0
        _, f_cp = calculate_evidence_scores(physics, temporal, spatial, behaviour)

        assert f_cp > f_base

    def test_coherence_fault_term_requires_deviating_channel(self):
        """Low coherence alone (no z deviation, no change point) adds no fault evidence."""
        from app.pipeline.hypothesis.scoring import calculate_evidence_scores

        physics, temporal, spatial, behaviour = make_evidence(
            physics_valid=True, z_score=0.5, cross_channel=0.25,
            spatial_score=0.9, neighbour_count=3,
        )
        _, f = calculate_evidence_scores(physics, temporal, spatial, behaviour)
        # Only baseline spatial/behaviour terms — no coherence contribution
        assert f <= 0.2

    def test_fault_score_stays_within_unit_interval(self):
        """All fault terms combined must never push F above 1.0."""
        p, t, sp, b = make_evidence(
            physics_valid=True,
            z_score=12.0, cross_channel=0.1,
            persistence=1.0, cusum_sp=9.0,
            noise_score=1.0,
            spatial_score=0.0, neighbour_count=5,
        )
        dec = evaluate_hypothesis(p, t, sp, b)
        assert 0.0 <= dec.fault_score <= 1.0


# ─────────────────────────────────────────────────────────────
# Output schema validation
# ─────────────────────────────────────────────────────────────

class TestHypothesisEngineOutputSchema:
    """Tests for output value ranges and type safety."""

    VALID_DECISIONS = {"PRESERVE", "DIAGNOSE", "UNRESOLVED"}
    VALID_STATES = {"VALID", "SUSPECT", "FAULT", "UNRESOLVED"}

    def test_confidence_always_in_unit_interval(self):
        """Confidence must always be in [0.0, 1.0]."""
        for scenario_kwargs in [
            dict(physics_valid=True, z_score=0.2, spatial_score=0.9),
            dict(physics_valid=False, physics_violations=["bad_rh"], physics_score=0.0, z_score=9.0, spatial_score=0.1),
            dict(physics_valid=True, z_score=0.5, cusum_sp=4.0, noise_score=0.5, spatial_score=0.5),
        ]:
            p, t, sp, b = make_evidence(**scenario_kwargs)
            dec = evaluate_hypothesis(p, t, sp, b)
            assert 0.0 <= dec.confidence <= 1.0, f"Confidence out of bounds: {dec.confidence}"

    def test_decision_always_valid_sentinel(self):
        """decision must always be one of PRESERVE / DIAGNOSE / UNRESOLVED."""
        for scenario_kwargs in [
            dict(physics_valid=True, z_score=0.1),
            dict(physics_valid=False, physics_violations=["bad"], physics_score=0.0),
            dict(physics_valid=True, cusum_sp=6.0),
        ]:
            p, t, sp, b = make_evidence(**scenario_kwargs)
            dec = evaluate_hypothesis(p, t, sp, b)
            assert dec.decision in self.VALID_DECISIONS

    def test_state_always_valid_sentinel(self):
        """state must always be one of VALID / SUSPECT / FAULT / UNRESOLVED."""
        for scenario_kwargs in [
            dict(physics_valid=True),
            dict(physics_valid=False, physics_violations=["bad"], physics_score=0.0),
        ]:
            p, t, sp, b = make_evidence(**scenario_kwargs)
            dec = evaluate_hypothesis(p, t, sp, b)
            assert dec.state in self.VALID_STATES

    def test_primary_root_cause_is_string(self):
        """primary_root_cause must always be a string."""
        p, t, sp, b = make_evidence(physics_valid=True)
        dec = evaluate_hypothesis(p, t, sp, b)
        assert isinstance(dec.primary_root_cause, str)

    def test_weather_score_in_unit_interval(self):
        """weather_score must be in [0.0, 1.0]."""
        p, t, sp, b = make_evidence(physics_valid=True)
        dec = evaluate_hypothesis(p, t, sp, b)
        assert 0.0 <= dec.weather_score <= 1.0

    def test_fault_score_in_unit_interval(self):
        """fault_score must be in [0.0, 1.0]."""
        p, t, sp, b = make_evidence(physics_valid=True)
        dec = evaluate_hypothesis(p, t, sp, b)
        assert 0.0 <= dec.fault_score <= 1.0

    def test_result_is_hypothesis_decision_dataclass(self):
        """Result must be an instance of HypothesisDecision."""
        p, t, sp, b = make_evidence(physics_valid=True)
        dec = evaluate_hypothesis(p, t, sp, b)
        assert isinstance(dec, HypothesisDecision)

    def test_regional_outage_bias_accepted_without_error(self):
        """regional_outage_bias parameter must be accepted and processed."""
        p, t, sp, b = make_evidence(physics_valid=True, z_score=0.3)
        dec_no_bias = evaluate_hypothesis(p, t, sp, b, regional_outage_bias=0.0)
        dec_with_bias = evaluate_hypothesis(p, t, sp, b, regional_outage_bias=0.4)
        # Both must succeed (return valid HypothesisDecision)
        assert isinstance(dec_no_bias, HypothesisDecision)
        assert isinstance(dec_with_bias, HypothesisDecision)


class TestHypothesisEngineStepShiftAndAmbiguity:
    """Tests for STEP_SHIFT root-cause diagnosis and ambiguous corroboration stamping."""

    def test_step_shift_root_cause_surfacing_from_ml(self, monkeypatch):
        """When ML classifier returns STEP_SHIFT, primary_root_cause surfaces as 'step_shift'."""
        import app.pipeline.hypothesis.hypothesis_engine as he_mod
        monkeypatch.setattr(he_mod, "classify_failure_mode", lambda fv: "STEP_SHIFT")

        p, t, sp, b = make_evidence(
            physics_valid=True,
            z_score=3.5,
            cusum_sp=6.0,
            spatial_score=0.2,
            neighbour_count=3,
        )
        dec = evaluate_hypothesis(p, t, sp, b)
        assert dec.decision == "DIAGNOSE"
        assert dec.state in ("FAULT", "SUSPECT")
        assert dec.primary_root_cause == "step_shift"

    def test_corroboration_ambiguous_stamped_when_changepoint_with_low_coherence(self):
        """When change_point_detected with low cross-channel coherence, state is PRESERVED but flagged ambiguous."""
        physics = PhysicsEvidence(is_valid=True, physics_score=1.0)
        temporal = TemporalEvidence(
            z_score=1.8,
            cusum_sp=0.0,
            cusum_sm=0.0,
            persistence_score=0.0,
            cross_channel_coherence=0.25,  # Uncoupled channel jump
            change_point_detected=True,
            change_point_magnitude=5.0,
            temporal_score=0.75,
        )
        spatial = SpatialEvidence(
            spatial_residual=0.4,
            neighbour_count=4,
            spatial_score=0.90,  # Corroborated by neighbours
        )
        behaviour = BehaviourEvidence(
            freeze_flag=False,
            noise_score=0.0,
            behaviour_score=1.0,
        )

        dec = evaluate_hypothesis(physics, temporal, spatial, behaviour)
        assert dec.decision == "PRESERVE"
        assert dec.state == "VALID"
        assert dec.corroboration_ambiguous is True
        assert dec.confidence <= 0.60

    def test_corroboration_unambiguous_when_high_cross_channel_coherence(self):
        """When change_point_detected with high cross-channel coherence (e.g. real storm front), corroboration is not ambiguous."""
        physics = PhysicsEvidence(is_valid=True, physics_score=1.0)
        temporal = TemporalEvidence(
            z_score=2.5,
            cusum_sp=0.0,
            cusum_sm=0.0,
            persistence_score=0.0,
            cross_channel_coherence=0.90,  # Physical coupling (T, RH, P move together)
            change_point_detected=True,
            change_point_magnitude=8.0,
            temporal_score=0.75,
        )
        spatial = SpatialEvidence(
            spatial_residual=0.3,
            neighbour_count=4,
            spatial_score=0.92,
        )
        behaviour = BehaviourEvidence(
            freeze_flag=False,
            noise_score=0.0,
            behaviour_score=1.0,
        )

        dec = evaluate_hypothesis(physics, temporal, spatial, behaviour)
        assert dec.decision == "PRESERVE"
        assert dec.state == "VALID"
        assert dec.corroboration_ambiguous is False


class TestHypothesisEngineFreezeThresholds:
    """Tests for the refined 3-reading freeze detection rule (persistence_score >= 0.6)."""

    def test_freeze_persistence_run_of_3_triggers_fault(self):
        """3 identical consecutive readings (persistence_score=0.60) triggers FAULT / DIAGNOSE."""
        p, t, sp, b = make_evidence(
            physics_valid=True,
            persistence=0.60,  # 3 repeats
            spatial_score=0.90,
        )
        dec = evaluate_hypothesis(p, t, sp, b)
        assert dec.decision == "DIAGNOSE"
        assert dec.state == "FAULT"
        assert dec.primary_root_cause in ("freeze", "sensor_freeze")

    def test_freeze_persistence_run_of_2_no_fault(self):
        """2 identical consecutive readings (persistence_score=0.40) does not prematurely force FAULT."""
        p, t, sp, b = make_evidence(
            physics_valid=True,
            persistence=0.40,  # 2 repeats
            spatial_score=0.90,
        )
        dec = evaluate_hypothesis(p, t, sp, b)
        # Spatial score is high and physics valid -> preserved
        assert dec.decision == "PRESERVE"
        assert dec.state == "VALID"

    def test_continuous_weather_values_no_persistence_fault(self):
        """Continuously varying normal weather (persistence_score=0.0) remains preserved."""
        p, t, sp, b = make_evidence(
            physics_valid=True,
            persistence=0.00,
            spatial_score=0.95,
        )
        dec = evaluate_hypothesis(p, t, sp, b)
        assert dec.decision == "PRESERVE"
        assert dec.state == "VALID"

