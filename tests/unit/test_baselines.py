"""Unit tests for baseline QC models and ablation wrapper."""

import math
import pytest
from app.benchmark.baselines import (
    threshold_qc_baseline,
    StatisticalBaseline,
    ml_only_baseline,
    AblationWrapper,
)
from app.benchmark.evaluator import (
    group_into_events,
    compute_event_level_metrics,
    compute_safety_metrics,
)


class TestThresholdQCBaseline:
    """Tests for threshold QC baseline."""

    def test_normal_observation(self):
        """Normal observation should not trigger fault."""
        obs = {
            "temperature_c": 25.0,
            "pressure_hpa": 1013.25,
            "humidity_rh": 60.0,
        }
        assert threshold_qc_baseline(obs) is False

    def test_temperature_too_high(self):
        """Temperature above 60°C should trigger fault."""
        obs = {
            "temperature_c": 65.0,
            "pressure_hpa": 1013.25,
            "humidity_rh": 60.0,
        }
        assert threshold_qc_baseline(obs) is True

    def test_temperature_too_low(self):
        """Temperature below -40°C should trigger fault."""
        obs = {
            "temperature_c": -45.0,
            "pressure_hpa": 1013.25,
            "humidity_rh": 60.0,
        }
        assert threshold_qc_baseline(obs) is True

    def test_pressure_too_high(self):
        """Pressure above 1100 hPa should trigger fault."""
        obs = {
            "temperature_c": 25.0,
            "pressure_hpa": 1150.0,
            "humidity_rh": 60.0,
        }
        assert threshold_qc_baseline(obs) is True

    def test_pressure_too_low(self):
        """Pressure below 900 hPa should trigger fault."""
        obs = {
            "temperature_c": 25.0,
            "pressure_hpa": 850.0,
            "humidity_rh": 60.0,
        }
        assert threshold_qc_baseline(obs) is True

    def test_rh_out_of_range(self):
        """RH outside 0-100% should trigger fault."""
        obs = {
            "temperature_c": 25.0,
            "pressure_hpa": 1013.25,
            "humidity_rh": 105.0,
        }
        assert threshold_qc_baseline(obs) is True

    def test_boundary_values(self):
        """Boundary values should not trigger fault."""
        obs = {
            "temperature_c": -40.0,
            "pressure_hpa": 900.0,
            "humidity_rh": 0.0,
        }
        assert threshold_qc_baseline(obs) is False

        obs = {
            "temperature_c": 60.0,
            "pressure_hpa": 1100.0,
            "humidity_rh": 100.0,
        }
        assert threshold_qc_baseline(obs) is False


class TestStatisticalBaseline:
    """Tests for statistical anomaly detector."""

    def test_initialization(self):
        """Test baseline initialization."""
        baseline = StatisticalBaseline(window=20, threshold=3.0)
        assert baseline.window == 20
        assert baseline.threshold == 3.0
        assert len(baseline.history_t) == 0

    def test_normal_observations(self):
        """Normal observations should not trigger fault."""
        baseline = StatisticalBaseline(window=10, threshold=3.0)

        # Feed normal observations
        for _ in range(15):
            obs = {
                "temperature_c": 25.0 + 0.1 * (len(baseline.history_t) % 5),
                "pressure_hpa": 1013.25,
                "humidity_rh": 60.0,
            }
            result = baseline.detect(obs)
            # Most should be normal
            assert result is False

    def test_spike_detection(self):
        """Spike should trigger fault after sufficient history."""
        baseline = StatisticalBaseline(window=10, threshold=3.0)

        # Build history with normal values
        for _ in range(15):
            obs = {
                "temperature_c": 25.0,
                "pressure_hpa": 1013.25,
                "humidity_rh": 60.0,
            }
            baseline.detect(obs)

        # Now inject a spike
        spike_obs = {
            "temperature_c": 40.0,  # 15°C spike
            "pressure_hpa": 1013.25,
            "humidity_rh": 60.0,
        }
        result = baseline.detect(spike_obs)
        # Should detect the spike (z-score will be high)
        assert result is True


class TestAblationWrapper:
    """Tests for ablation wrapper."""

    def test_ablation_types(self):
        """Test that all ablation types are defined."""
        assert len(AblationWrapper.ABLATION_TYPES) == 7
        assert "no_physics" in AblationWrapper.ABLATION_TYPES
        assert "no_temporal" in AblationWrapper.ABLATION_TYPES
        assert "no_spatial" in AblationWrapper.ABLATION_TYPES
        assert "no_behaviour" in AblationWrapper.ABLATION_TYPES
        assert "no_ml_classifier" in AblationWrapper.ABLATION_TYPES
        assert "no_hypothesis_engine" in AblationWrapper.ABLATION_TYPES
        assert "no_edge_gate" in AblationWrapper.ABLATION_TYPES

    def test_zero_physics(self):
        """Test that zero_physics returns neutral evidence."""
        from app.pipeline.results import PhysicsEvidence

        evidence = AblationWrapper.zero_physics()
        assert isinstance(evidence, PhysicsEvidence)
        assert evidence.is_valid is True
        assert evidence.physics_score == 1.0
        assert evidence.violations == []

    def test_zero_temporal(self):
        """Test that zero_temporal returns neutral evidence."""
        from app.pipeline.results import TemporalEvidence

        evidence = AblationWrapper.zero_temporal()
        assert isinstance(evidence, TemporalEvidence)
        assert evidence.z_score == 0.0
        assert evidence.persistence_score == 0.0
        assert evidence.temporal_score == 1.0

    def test_zero_spatial(self):
        """Test that zero_spatial returns neutral evidence."""
        from app.pipeline.results import SpatialEvidence

        evidence = AblationWrapper.zero_spatial()
        assert isinstance(evidence, SpatialEvidence)
        assert evidence.spatial_score == 1.0
        assert evidence.neighbour_count == 0

    def test_zero_behaviour(self):
        """Test that zero_behaviour returns neutral evidence."""
        from app.pipeline.results import BehaviourEvidence

        evidence = AblationWrapper.zero_behaviour()
        assert isinstance(evidence, BehaviourEvidence)
        assert evidence.freeze_flag is False
        assert evidence.noise_score == 0.0
        assert evidence.behaviour_score == 1.0


class TestEventLevelMetrics:
    """Tests for event-level metrics computation."""

    def test_group_into_events_no_faults(self):
        """Test grouping with no faults."""
        labels = ["NORMAL", "NORMAL", "NORMAL", "NORMAL"]
        predictions = ["NORMAL", "NORMAL", "NORMAL", "NORMAL"]
        gt_events, detected_events = group_into_events(labels, predictions)
        assert len(gt_events) == 0
        assert len(detected_events) == 0

    def test_group_into_events_single_fault(self):
        """Test grouping with single fault event."""
        labels = ["NORMAL", "FAULT", "FAULT", "NORMAL"]
        predictions = ["NORMAL", "FAULT", "FAULT", "NORMAL"]
        gt_events, detected_events = group_into_events(labels, predictions)
        assert len(gt_events) == 1
        assert gt_events[0] == (1, 2)
        assert len(detected_events) == 1
        assert detected_events[0] == (1, 2)

    def test_group_into_events_multiple_faults(self):
        """Test grouping with multiple fault events."""
        labels = ["NORMAL", "FAULT", "FAULT", "NORMAL", "NORMAL", "FAULT", "NORMAL"]
        predictions = ["NORMAL", "FAULT", "FAULT", "NORMAL", "NORMAL", "FAULT", "NORMAL"]
        gt_events, detected_events = group_into_events(labels, predictions)
        assert len(gt_events) == 2
        assert gt_events[0] == (1, 2)
        assert gt_events[1] == (5, 5)

    def test_compute_event_level_metrics_perfect_detection(self):
        """Test event metrics with perfect detection."""
        gt_events = [(1, 2), (5, 5)]
        detected_events = [(1, 2), (5, 5)]
        labels = ["NORMAL", "FAULT", "FAULT", "NORMAL", "NORMAL", "FAULT", "NORMAL"]
        predictions = ["NORMAL", "FAULT", "FAULT", "NORMAL", "NORMAL", "FAULT", "NORMAL"]

        metrics = compute_event_level_metrics(gt_events, detected_events, labels, predictions)
        assert metrics["total_events"] == 2
        assert metrics["events_detected"] == 2
        assert metrics["event_recall"] == 1.0
        assert metrics["false_events"] == 0

    def test_compute_event_level_metrics_partial_detection(self):
        """Test event metrics with partial detection."""
        gt_events = [(1, 2), (5, 5)]
        detected_events = [(1, 2)]  # Only first event detected
        labels = ["NORMAL", "FAULT", "FAULT", "NORMAL", "NORMAL", "FAULT", "NORMAL"]
        predictions = ["NORMAL", "FAULT", "FAULT", "NORMAL", "NORMAL", "NORMAL", "NORMAL"]

        metrics = compute_event_level_metrics(gt_events, detected_events, labels, predictions)
        assert metrics["total_events"] == 2
        assert metrics["events_detected"] == 1
        assert metrics["event_recall"] == 0.5


class TestSafetyMetrics:
    """Tests for safety metrics computation."""

    def test_no_healing(self):
        """Test safety metrics with no healing."""
        healed_samples = [
            {"is_healed": False, "healed_temp": None, "physics_validated": True, "was_fault": True},
        ]
        ground_truth_temps = [25.0]

        metrics = compute_safety_metrics(healed_samples, ground_truth_temps)
        assert metrics["total_healed"] == 0
        assert metrics["total_refusals"] == 1
        assert metrics["phvr"] == 0.0
        assert metrics["false_healing_rate"] == 0.0

    def test_successful_healing(self):
        """Test safety metrics with successful healing."""
        healed_samples = [
            {"is_healed": True, "healed_temp": 25.0, "physics_validated": True, "was_fault": True},
        ]
        ground_truth_temps = [25.0]

        metrics = compute_safety_metrics(healed_samples, ground_truth_temps)
        assert metrics["total_healed"] == 1
        assert metrics["phvr"] == 0.0
        assert metrics["false_healing_rate"] == 0.0

    def test_physics_violation(self):
        """Test safety metrics with physics violation."""
        healed_samples = [
            {"is_healed": True, "healed_temp": 25.0, "physics_validated": False, "was_fault": True},
        ]
        ground_truth_temps = [25.0]

        metrics = compute_safety_metrics(healed_samples, ground_truth_temps)
        assert metrics["total_healed"] == 1
        assert metrics["phvr"] == 1.0
        assert metrics["unsafe_healing_rate"] == 1.0

    def test_inaccurate_healing(self):
        """Test safety metrics with inaccurate healing."""
        healed_samples = [
            {"is_healed": True, "healed_temp": 30.0, "physics_validated": True, "was_fault": True},
        ]
        ground_truth_temps = [25.0]

        metrics = compute_safety_metrics(healed_samples, ground_truth_temps)
        assert metrics["total_healed"] == 1
        # Error is 5.0 > 2.0 threshold, so unsafe
        assert metrics["unsafe_healing_rate"] == 1.0
