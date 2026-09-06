"""Comprehensive unit tests for Self-Healing Cascade Engine.

Edge cases covered:
- Confidence gate: passes at exactly the min threshold (0.70)
- Confidence gate: fails at 0.699 (just below threshold)
- Confidence gate: fails on PRESERVE decision (not DIAGNOSE)
- Confidence gate: fails on high regional outage fraction (>= 0.40)
- Confidence gate: passes with high confidence, low outage
- Confidence gate: fails at regional outage = 0.40 exactly
- Confidence gate: fails if decision is DO_NOT_HEAL
- Tier-3 climatology: returns plausible values for temperature, pressure, humidity
- Tier-3 climatology: returns tuple (value, confidence) correctly
- Tier-3 climatology: temperature in valid range [0, 45]
- Tier-3 climatology: humidity in valid range [0, 100]
- Tier-3 climatology: confidence == 0.50 (lowest-priority heal)
- Physics projection: RH > 100 clamped to 100
- Physics projection: RH < 0 clamped to 0
- Physics projection: temp > 60°C clamped to 60°C
- Physics projection: temp < -80°C clamped to -80°C
- Physics projection: pressure < 300 clamped to 300
- Physics projection: pressure > 1100 clamped to 1100
- Physics projection: valid values pass through unchanged
- Physics projection: vapour pressure consistency (e <= es(T))
"""
import pytest
from app.pipeline.hypothesis.hypothesis_engine import HypothesisDecision
from app.pipeline.healing.confidence_gate import evaluate_confidence_gate
from app.pipeline.healing.tier3_climatology import reconstruct_tier3_climatology
from app.pipeline.healing.physics_projection import project_physics_constraints
from app.pipeline.physics.thermodynamics import (
    saturation_vapor_pressure_es,
    vapor_pressure_e,
)
from app.config import settings


def make_diagnose_hyp(confidence: float) -> HypothesisDecision:
    """Helper: create a DIAGNOSE HypothesisDecision with given confidence."""
    return HypothesisDecision(
        decision="DIAGNOSE",
        state="FAULT",
        confidence=confidence,
        weather_score=0.1,
        fault_score=0.9,
        primary_root_cause="sensor_freeze",
    )


def make_preserve_hyp() -> HypothesisDecision:
    """Helper: create a PRESERVE HypothesisDecision."""
    return HypothesisDecision(
        decision="PRESERVE",
        state="VALID",
        confidence=0.95,
        weather_score=0.9,
        fault_score=0.1,
        primary_root_cause=None,
    )


# ─────────────────────────────────────────────────────────────
# evaluate_confidence_gate
# ─────────────────────────────────────────────────────────────

class TestConfidenceGate:
    """Tests for the multi-gate safety validation before reconstruction."""

    def test_passes_with_high_confidence_low_outage(self):
        """High confidence (0.85), DIAGNOSE, low outage → gate passes."""
        assert evaluate_confidence_gate(make_diagnose_hyp(0.85), regional_outage_fraction=0.10) is True

    def test_passes_at_exact_min_confidence_threshold(self):
        """Confidence exactly at minimum threshold → gate passes."""
        min_conf = settings.CONFIDENCE_GATE_MIN  # typically 0.70
        hyp = make_diagnose_hyp(min_conf)
        assert evaluate_confidence_gate(hyp, regional_outage_fraction=0.0) is True

    def test_fails_just_below_min_confidence(self):
        """Confidence just below minimum threshold → gate fails."""
        min_conf = settings.CONFIDENCE_GATE_MIN
        hyp = make_diagnose_hyp(min_conf - 0.001)
        assert evaluate_confidence_gate(hyp) is False

    def test_fails_with_low_confidence(self):
        """Very low confidence (0.50) → gate fails."""
        assert evaluate_confidence_gate(make_diagnose_hyp(0.50)) is False

    def test_fails_when_decision_is_preserve(self):
        """PRESERVE decision (not DIAGNOSE) → gate must fail (nothing to heal)."""
        assert evaluate_confidence_gate(make_preserve_hyp()) is False

    def test_fails_when_decision_is_do_not_heal(self):
        """DO_NOT_HEAL decision → gate must fail."""
        hyp = HypothesisDecision(
            decision="DO_NOT_HEAL",
            state="UNRESOLVED",
            confidence=0.80,
            weather_score=0.5,
            fault_score=0.5,
            primary_root_cause=None,
        )
        assert evaluate_confidence_gate(hyp) is False

    def test_fails_at_regional_outage_threshold(self):
        """Regional outage fraction at exactly the threshold → gate fails."""
        threshold = settings.REGIONAL_OUTAGE_THRESHOLD  # typically 0.40
        assert evaluate_confidence_gate(make_diagnose_hyp(0.85), regional_outage_fraction=threshold) is False

    def test_fails_above_regional_outage_threshold(self):
        """Regional outage fraction above threshold → gate fails."""
        assert evaluate_confidence_gate(make_diagnose_hyp(0.90), regional_outage_fraction=0.50) is False

    def test_passes_just_below_regional_outage_threshold(self):
        """Regional outage fraction just below threshold → gate passes (confidence OK)."""
        threshold = settings.REGIONAL_OUTAGE_THRESHOLD
        assert evaluate_confidence_gate(make_diagnose_hyp(0.85), regional_outage_fraction=threshold - 0.01) is True

    def test_returns_bool_type(self):
        """evaluate_confidence_gate must return a Python bool."""
        result = evaluate_confidence_gate(make_diagnose_hyp(0.85))
        assert isinstance(result, bool)

    def test_zero_confidence_fails(self):
        """Confidence of 0.0 → gate fails immediately."""
        assert evaluate_confidence_gate(make_diagnose_hyp(0.0)) is False

    def test_perfect_confidence_passes(self):
        """Confidence of 1.0 → gate passes (provided all other gates OK)."""
        assert evaluate_confidence_gate(make_diagnose_hyp(1.0), regional_outage_fraction=0.0) is True


# ─────────────────────────────────────────────────────────────
# reconstruct_tier3_climatology
# ─────────────────────────────────────────────────────────────

class TestTier3Climatology:
    """Tests for Tier-3 climatological fallback reconstruction."""

    def test_temperature_returns_plausible_value(self):
        """Climatology temperature must be within a reasonable global range [0, 45] °C."""
        val, conf = reconstruct_tier3_climatology("temperature_c")
        assert 0.0 <= val <= 45.0, f"Climatology temp out of range: {val}"

    def test_temperature_confidence_is_low(self):
        """Tier-3 is lowest-priority → confidence must be 0.50."""
        _, conf = reconstruct_tier3_climatology("temperature_c")
        assert conf == pytest.approx(0.50, abs=0.001)

    def test_humidity_returns_plausible_value(self):
        """Climatology humidity must be within [0.0, 100.0] %."""
        val, conf = reconstruct_tier3_climatology("humidity_rh")
        assert 0.0 <= val <= 100.0, f"Climatology RH out of range: {val}"

    def test_humidity_confidence_is_low(self):
        """Tier-3 humidity confidence must be 0.50."""
        _, conf = reconstruct_tier3_climatology("humidity_rh")
        assert conf == pytest.approx(0.50, abs=0.001)

    def test_pressure_returns_plausible_value(self):
        """Climatology pressure must be within [900, 1100] hPa."""
        val, conf = reconstruct_tier3_climatology("pressure_hpa")
        assert 900.0 <= val <= 1100.0, f"Climatology pressure out of range: {val}"

    def test_returns_tuple_of_float_float(self):
        """reconstruct_tier3_climatology must return (float, float)."""
        result = reconstruct_tier3_climatology("temperature_c")
        assert isinstance(result, tuple)
        assert len(result) == 2
        val, conf = result
        assert isinstance(val, float)
        assert isinstance(conf, float)


# ─────────────────────────────────────────────────────────────
# project_physics_constraints
# ─────────────────────────────────────────────────────────────

class TestPhysicsProjection:
    """Tests for physics constraint projection on reconstructed values."""

    # ── Humidity clamping ────────────────────────────────────

    def test_rh_above_100_clamped_to_100(self):
        """RH > 100% must be projected to 100.0%."""
        _, _, rh = project_physics_constraints(25.0, 1013.25, 110.0)
        assert rh == 100.0

    def test_rh_below_0_clamped_to_0(self):
        """RH < 0% must be projected to 0.0%."""
        _, _, rh = project_physics_constraints(25.0, 1013.25, -5.0)
        assert rh == 0.0

    def test_rh_exactly_100_passes_unchanged(self):
        """RH = 100.0 is valid (saturation) — must pass through."""
        _, _, rh = project_physics_constraints(25.0, 1013.25, 100.0)
        assert rh == 100.0

    def test_rh_exactly_0_passes_unchanged(self):
        """RH = 0.0 is a valid (bone-dry) reading — must pass through."""
        _, _, rh = project_physics_constraints(25.0, 1013.25, 0.0)
        assert rh == pytest.approx(0.0, abs=0.001)

    # ── Temperature clamping ─────────────────────────────────

    def test_temp_above_max_clamped(self):
        """Temperature > 60°C must be clamped to 60.0°C."""
        t, _, _ = project_physics_constraints(120.0, 1013.25, 50.0)
        assert t == 60.0

    def test_temp_below_min_clamped(self):
        """Temperature < -80°C must be clamped to -80.0°C."""
        t, _, _ = project_physics_constraints(-200.0, 1013.25, 50.0)
        assert t == -80.0

    def test_valid_temp_passes_unchanged(self):
        """Valid temperature (25°C) must pass through unchanged."""
        t, _, _ = project_physics_constraints(25.0, 1013.25, 60.0)
        assert t == pytest.approx(25.0, abs=0.001)

    # ── Pressure clamping ────────────────────────────────────

    def test_pressure_above_max_clamped(self):
        """Pressure > 1100 hPa must be clamped to 1100.0 hPa."""
        _, p, _ = project_physics_constraints(20.0, 1500.0, 60.0)
        assert p == 1100.0

    def test_pressure_below_min_clamped(self):
        """Pressure < 300 hPa must be clamped to 300.0 hPa."""
        _, p, _ = project_physics_constraints(20.0, 100.0, 60.0)
        assert p == 300.0

    def test_valid_pressure_passes_unchanged(self):
        """Valid pressure (1013.25 hPa) must pass through unchanged."""
        _, p, _ = project_physics_constraints(25.0, 1013.25, 60.0)
        assert p == pytest.approx(1013.25, abs=0.01)

    # ── Vapour pressure consistency ──────────────────────────

    def test_vapour_pressure_consistency_after_projection(self):
        """After projection, actual vapour pressure e must not exceed saturation es(T)."""
        for t, p, rh in [
            (25.0, 1013.25, 110.0),  # oversaturated RH
            (0.0, 1013.25, 50.0),     # cold, normal RH
            (40.0, 950.0, 80.0),      # hot, high RH
            (-10.0, 1013.25, 90.0),   # freezing, high RH
        ]:
            t_proj, p_proj, rh_proj = project_physics_constraints(t, p, rh)
            es = saturation_vapor_pressure_es(t_proj)
            e = vapor_pressure_e(t_proj, rh_proj)
            assert e <= es + 0.001, \
                f"Vapour pressure consistency violated: e={e:.4f} > es={es:.4f} at T={t_proj}, RH={rh_proj}"

    def test_valid_observation_passes_unchanged(self):
        """Completely valid inputs (T=20, P=1013.25, RH=65) must pass through unchanged."""
        t, p, rh = project_physics_constraints(20.0, 1013.25, 65.0)
        assert t == pytest.approx(20.0, abs=0.001)
        assert p == pytest.approx(1013.25, abs=0.01)
        assert rh == pytest.approx(65.0, abs=0.001)

    def test_returns_tuple_of_three_floats(self):
        """project_physics_constraints must return (float, float, float)."""
        result = project_physics_constraints(25.0, 1013.25, 60.0)
        assert isinstance(result, tuple)
        assert len(result) == 3
        for val in result:
            assert isinstance(val, float)

    def test_extreme_cold_and_dry_valid(self):
        """Very cold, very dry conditions must be accepted without clamping."""
        t, p, rh = project_physics_constraints(-50.0, 800.0, 5.0)
        assert t == pytest.approx(-50.0, abs=0.001)
        assert rh == pytest.approx(5.0, abs=0.001)

    def test_multiple_violations_all_corrected(self):
        """All three parameters violating bounds simultaneously → all must be corrected."""
        t, p, rh = project_physics_constraints(200.0, 5.0, 150.0)
        assert t <= 60.0
        assert p >= 300.0
        assert rh <= 100.0
