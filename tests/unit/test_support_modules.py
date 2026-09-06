"""Unit tests for small pipeline support modules (energy, evidence, health, edge)."""
import pytest

from app.pipeline.energy.escalation_policy import determine_transmission_priority
from app.pipeline.energy.energy_metrics import compute_energy_savings
from app.pipeline.evidence.evidence_quality import EvidenceQualityVector
from app.pipeline.evidence.regional_outage import compute_regional_outage_signal
from app.pipeline.evidence.training_lineage import filter_valid_lineage_rows
from app.pipeline.evidence.trusted_predictor_mask import apply_trusted_predictor_mask
from app.pipeline.health.health_score import compute_health_score
from app.pipeline.health.maintenance import generate_maintenance_recommendation
from app.pipeline.edge.rate_of_change import check_rate_of_change


class TestTransmissionPriority:
    def test_critical_edge_state_escalates(self):
        assert determine_transmission_priority("CRITICAL", False) == "CRITICAL"

    def test_cusum_trigger_escalates_to_critical(self):
        assert determine_transmission_priority("NORMAL", True) == "CRITICAL"

    def test_suspicious_edge_state(self):
        assert determine_transmission_priority("SUSPICIOUS", False) == "SUSPICIOUS"

    def test_normal_state(self):
        assert determine_transmission_priority("NORMAL", False) == "NORMAL"


class TestRegionalOutage:
    def test_outage_above_threshold(self):
        assert compute_regional_outage_signal(2, 5, threshold=0.4) is True

    def test_outage_below_threshold(self):
        assert compute_regional_outage_signal(1, 5, threshold=0.4) is False

    def test_zero_total_count_never_triggers(self):
        assert compute_regional_outage_signal(1, 0) is False


class TestTrainingLineage:
    def test_filters_to_valid_rows_only(self):
        rows = [
            {"id": 1, "observation_state": "VALID"},
            {"id": 2, "observation_state": "FAULT"},
            {"id": 3, "observation_state": None},
        ]
        assert [r["id"] for r in filter_valid_lineage_rows(rows)] == [1]

    def test_empty_input(self):
        assert filter_valid_lineage_rows([]) == []


class TestTrustedPredictorMask:
    def test_removes_suspect_channels(self):
        channels = {"temperature_c": 25.0, "pressure_hpa": 1013.0, "humidity_rh": 60.0}
        masked = apply_trusted_predictor_mask(channels, {"temperature_c"})
        assert masked == {"pressure_hpa": 1013.0, "humidity_rh": 60.0}

    def test_no_suspects_keeps_all(self):
        channels = {"temperature_c": 25.0}
        assert apply_trusted_predictor_mask(channels, set()) == channels


class TestHealthScore:
    def test_healthy_sensor_scores_high(self):
        assert compute_health_score(0.0, 0.0, 0.0) == 100.0

    def test_degraded_sensor_reduces_score(self):
        assert compute_health_score(1.0, 1.0, 0.05) == pytest.approx(100.0 - 10.0 - 1.0)

    def test_score_clamped_to_lower_bound(self):
        assert compute_health_score(20.0, 20.0, 5.0) == 0.0

    def test_score_clamped_to_upper_bound(self):
        assert compute_health_score(-5.0, -5.0, -1.0) == 100.0


class TestMaintenanceRecommendation:
    def test_urgent_when_below_40(self):
        assert generate_maintenance_recommendation(30.0) == "URGENT: Replace sensor module"

    def test_schedule_when_below_70(self):
        assert generate_maintenance_recommendation(50.0) == "SCHEDULE: Recalibrate sensor on next visit"

    def test_healthy_otherwise(self):
        assert generate_maintenance_recommendation(90.0) == "HEALTHY: No maintenance required"


class TestEnergyMetrics:
    def test_savings_when_sending_less(self):
        assert compute_energy_savings(100, 200) == pytest.approx(50.0)

    def test_savings_clamped_at_zero_when_sending_more(self):
        assert compute_energy_savings(300, 200) == 0.0

    def test_zero_baseline_returns_zero(self):
        assert compute_energy_savings(100, 0) == 0.0


class TestRateOfChange:
    def test_normal_rate(self):
        assert check_rate_of_change(30.0, 20.0, 5.0) == pytest.approx(2.0)

    def test_zero_dt_returns_zero(self):
        assert check_rate_of_change(30.0, 20.0, 0.0) == 0.0

    def test_missing_values_return_zero(self):
        assert check_rate_of_change(None, 20.0, 5.0) == 0.0


class TestEvidenceQualityVector:
    def test_defaults_are_full_quality(self):
        v = EvidenceQualityVector()
        assert v.quality_p == v.quality_t == v.quality_s == v.quality_d == v.quality_h == 1.0

    def test_custom_quality_values(self):
        v = EvidenceQualityVector(quality_p=0.4, quality_t=0.8)
        assert v.quality_p == 0.4
        assert v.quality_t == 0.8
        assert v.quality_s == 1.0
