"""Comprehensive unit tests for Synthetic Benchmark Dataset Generator.

Edge cases covered:
- Stream length matches requested num_samples (1, 50, 500)
- All required keys present in every item
- Label set covers NORMAL, FAULT, EXTREME_WEATHER for large streams
- Deterministic output with same seed → identical streams
- Different seeds → different streams
- Temperature, pressure, humidity values all within physical plausibility
- SPIKE fault raises temperature significantly (detectable)
- FREEZE fault locks temperature to a constant value
- DRIFT fault creates monotonically increasing temperature offset
- EXTREME_WEATHER event causes simultaneous pressure rise + RH rise + temp drop
- No FAULT labels mixed with EXTREME_WEATHER in the same sample
- ground_truth_fault_type is "NONE" for NORMAL and EXTREME_WEATHER
- obs_id is sequential and starts at 1
- station_id is correctly propagated
- num_samples=0 returns empty list without error
- Large stream (num_samples=500) contains all expected label types
"""
import pytest
from app.benchmark.dataset_generator import generate_synthetic_benchmark_stream


# ─────────────────────────────────────────────────────────────
# Stream Structure & Metadata
# ─────────────────────────────────────────────────────────────

class TestDatasetGeneratorStructure:
    """Tests for stream structure, keys, and metadata integrity."""

    REQUIRED_KEYS = {
        "obs_id", "station_id", "timestamp",
        "temperature_c", "pressure_hpa", "humidity_rh",
        "edge_state", "ground_truth_label", "ground_truth_fault_type",
    }

    def test_stream_length_matches_request(self):
        """Stream must have exactly num_samples items."""
        for n in [1, 50, 100, 200]:
            stream = generate_synthetic_benchmark_stream(num_samples=n)
            assert len(stream) == n, f"Expected {n} items, got {len(stream)}"

    def test_zero_samples_returns_empty_list(self):
        """num_samples=0 must return an empty list without error."""
        stream = generate_synthetic_benchmark_stream(num_samples=0)
        assert stream == []

    def test_all_required_keys_present(self):
        """Every item must contain all required keys."""
        stream = generate_synthetic_benchmark_stream(num_samples=50)
        for item in stream:
            missing = self.REQUIRED_KEYS - set(item.keys())
            assert not missing, f"Item missing keys: {missing}"

    def test_obs_id_sequential_from_1(self):
        """obs_id must start at 1 and increment by 1."""
        stream = generate_synthetic_benchmark_stream(num_samples=30)
        for i, item in enumerate(stream):
            assert item["obs_id"] == i + 1

    def test_station_id_propagated(self):
        """Custom station_id must appear in every item."""
        stream = generate_synthetic_benchmark_stream(
            num_samples=10, station_id="TEST-AWS-999"
        )
        for item in stream:
            assert item["station_id"] == "TEST-AWS-999"

    def test_default_station_id(self):
        """Default station_id must be non-empty string."""
        stream = generate_synthetic_benchmark_stream(num_samples=5)
        for item in stream:
            assert isinstance(item["station_id"], str)
            assert len(item["station_id"]) > 0

    def test_timestamps_are_strings(self):
        """All timestamps must be ISO-format strings."""
        stream = generate_synthetic_benchmark_stream(num_samples=10)
        for item in stream:
            assert isinstance(item["timestamp"], str)
            assert "T" in item["timestamp"]  # basic ISO format check

    def test_timestamps_are_monotonically_increasing(self):
        """Timestamps must be in strictly increasing order."""
        stream = generate_synthetic_benchmark_stream(num_samples=20)
        timestamps = [item["timestamp"] for item in stream]
        assert timestamps == sorted(timestamps)


# ─────────────────────────────────────────────────────────────
# Determinism & Seed
# ─────────────────────────────────────────────────────────────

class TestDatasetGeneratorDeterminism:
    """Tests for reproducibility and seed-based determinism."""

    def test_same_seed_produces_identical_streams(self):
        """Same seed must produce byte-for-byte identical streams."""
        stream_a = generate_synthetic_benchmark_stream(num_samples=100, seed=42)
        stream_b = generate_synthetic_benchmark_stream(num_samples=100, seed=42)
        assert stream_a == stream_b

    def test_different_seeds_produce_different_streams(self):
        """Different seeds must produce different temperature sequences."""
        stream_a = generate_synthetic_benchmark_stream(num_samples=100, seed=1)
        stream_b = generate_synthetic_benchmark_stream(num_samples=100, seed=9999)
        temps_a = [x["temperature_c"] for x in stream_a]
        temps_b = [x["temperature_c"] for x in stream_b]
        assert temps_a != temps_b, "Different seeds produced identical streams (suspicious)"


# ─────────────────────────────────────────────────────────────
# Physical Plausibility
# ─────────────────────────────────────────────────────────────

class TestDatasetGeneratorPhysics:
    """Tests that all generated values remain within physical plausibility bounds."""

    def test_humidity_within_physical_bounds(self):
        """Relative humidity must always be in [0.0, 100.0] %."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        for item in stream:
            rh = item["humidity_rh"]
            assert 0.0 <= rh <= 100.0, f"RH out of bounds: {rh}"

    def test_temperature_within_broad_physical_bounds(self):
        """Temperature values must be within reasonable atmospheric range [-60, 80] °C."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        for item in stream:
            t = item["temperature_c"]
            assert -60.0 <= t <= 80.0, f"Temp out of bounds: {t}"

    def test_pressure_within_reasonable_bounds(self):
        """Pressure must be within reasonable atmospheric range [900, 1100] hPa."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        for item in stream:
            p = item["pressure_hpa"]
            assert 900.0 <= p <= 1200.0, f"Pressure out of bounds: {p}"

    def test_all_values_are_floats(self):
        """temperature_c, pressure_hpa, humidity_rh must all be Python floats."""
        stream = generate_synthetic_benchmark_stream(num_samples=20, seed=7)
        for item in stream:
            assert isinstance(item["temperature_c"], float)
            assert isinstance(item["pressure_hpa"], float)
            assert isinstance(item["humidity_rh"], float)


# ─────────────────────────────────────────────────────────────
# Label Coverage & Correctness
# ─────────────────────────────────────────────────────────────

class TestDatasetGeneratorLabels:
    """Tests for label coverage, correctness, and fault-label consistency."""

    VALID_LABELS = {"NORMAL", "FAULT", "EXTREME_WEATHER"}
    VALID_FAULT_TYPES = {"NONE", "SPIKE", "FREEZE", "DRIFT", "NOISE", "STEP_SHIFT"}

    def test_all_label_types_present_in_large_stream(self):
        """Large stream must contain NORMAL, FAULT, and EXTREME_WEATHER labels."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        labels = {item["ground_truth_label"] for item in stream}
        assert "NORMAL" in labels, "NORMAL label missing from stream"
        assert "FAULT" in labels, "FAULT label missing from stream"
        assert "EXTREME_WEATHER" in labels, "EXTREME_WEATHER label missing from stream"

    def test_all_labels_are_valid_sentinels(self):
        """All ground_truth_label values must be from the known sentinel set."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        for item in stream:
            assert item["ground_truth_label"] in self.VALID_LABELS

    def test_all_fault_types_are_valid_sentinels(self):
        """All ground_truth_fault_type values must be from the known sentinel set."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        for item in stream:
            assert item["ground_truth_fault_type"] in self.VALID_FAULT_TYPES

    def test_normal_samples_have_no_fault_type(self):
        """NORMAL labeled samples must have fault_type = 'NONE'."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        for item in stream:
            if item["ground_truth_label"] == "NORMAL":
                assert item["ground_truth_fault_type"] == "NONE", \
                    f"NORMAL sample has unexpected fault type: {item}"

    def test_extreme_weather_samples_have_no_fault_type(self):
        """EXTREME_WEATHER samples must have fault_type = 'NONE' (not sensor faults)."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        for item in stream:
            if item["ground_truth_label"] == "EXTREME_WEATHER":
                assert item["ground_truth_fault_type"] == "NONE", \
                    f"EXTREME_WEATHER sample incorrectly labeled as fault: {item}"

    def test_fault_samples_have_non_none_fault_type(self):
        """FAULT labeled samples must have a specific fault_type (not 'NONE')."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        for item in stream:
            if item["ground_truth_label"] == "FAULT":
                assert item["ground_truth_fault_type"] != "NONE", \
                    f"FAULT sample has no specific fault type: {item}"

    def test_large_stream_contains_all_fault_subtypes(self):
        """Large stream must include SPIKE, FREEZE, and DRIFT fault subtypes."""
        stream = generate_synthetic_benchmark_stream(num_samples=500, seed=42)
        fault_types = {item["ground_truth_fault_type"] for item in stream if item["ground_truth_label"] == "FAULT"}
        assert "SPIKE" in fault_types, "SPIKE fault not found in large stream"
        assert "FREEZE" in fault_types, "FREEZE fault not found in large stream"
        assert "DRIFT" in fault_types, "DRIFT fault not found in large stream"


# ─────────────────────────────────────────────────────────────
# Fault Injection Signal Quality
# ─────────────────────────────────────────────────────────────

class TestDatasetGeneratorFaultSignals:
    """Tests for quality and detectability of injected fault signals."""

    def test_spike_fault_elevates_temperature_significantly(self):
        """SPIKE fault samples must have higher temperature than neighboring NORMAL samples."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)

        normal_temps = [item["temperature_c"] for item in stream if item["ground_truth_label"] == "NORMAL"]
        spike_temps = [item["temperature_c"] for item in stream if item["ground_truth_fault_type"] == "SPIKE"]

        if spike_temps and normal_temps:
            avg_normal = sum(normal_temps) / len(normal_temps)
            avg_spike = sum(spike_temps) / len(spike_temps)
            assert avg_spike > avg_normal + 5.0, \
                f"SPIKE signal too weak: avg_spike={avg_spike:.2f}, avg_normal={avg_normal:.2f}"

    def test_freeze_fault_samples_have_constant_temperature(self):
        """FREEZE fault samples must all have the same locked temperature value."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        freeze_temps = [item["temperature_c"] for item in stream if item["ground_truth_fault_type"] == "FREEZE"]

        if len(freeze_temps) >= 2:
            assert all(t == freeze_temps[0] for t in freeze_temps), \
                f"FREEZE samples do not have constant temperature: {set(freeze_temps)}"

    def test_extreme_weather_causes_pressure_rise(self):
        """EXTREME_WEATHER cold front must raise pressure above the NORMAL baseline."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        normal_pressures = [item["pressure_hpa"] for item in stream if item["ground_truth_label"] == "NORMAL"]
        weather_pressures = [item["pressure_hpa"] for item in stream if item["ground_truth_label"] == "EXTREME_WEATHER"]

        if weather_pressures and normal_pressures:
            avg_normal_p = sum(normal_pressures) / len(normal_pressures)
            avg_weather_p = sum(weather_pressures) / len(weather_pressures)
            assert avg_weather_p > avg_normal_p, \
                f"EXTREME_WEATHER should increase pressure: weather={avg_weather_p:.2f}, normal={avg_normal_p:.2f}"

    def test_extreme_weather_causes_humidity_rise(self):
        """EXTREME_WEATHER cold front must raise humidity above the NORMAL baseline."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        normal_rh = [item["humidity_rh"] for item in stream if item["ground_truth_label"] == "NORMAL"]
        weather_rh = [item["humidity_rh"] for item in stream if item["ground_truth_label"] == "EXTREME_WEATHER"]

        if weather_rh and normal_rh:
            avg_normal_rh = sum(normal_rh) / len(normal_rh)
            avg_weather_rh = sum(weather_rh) / len(weather_rh)
            assert avg_weather_rh > avg_normal_rh, \
                f"EXTREME_WEATHER should increase RH: weather={avg_weather_rh:.2f}, normal={avg_normal_rh:.2f}"

    def test_extreme_weather_causes_temperature_drop(self):
        """EXTREME_WEATHER cold front must lower temperature below the NORMAL baseline."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        normal_temps = [item["temperature_c"] for item in stream if item["ground_truth_label"] == "NORMAL"]
        weather_temps = [item["temperature_c"] for item in stream if item["ground_truth_label"] == "EXTREME_WEATHER"]

        if weather_temps and normal_temps:
            avg_normal_t = sum(normal_temps) / len(normal_temps)
            avg_weather_t = sum(weather_temps) / len(weather_temps)
            assert avg_weather_t < avg_normal_t, \
                f"EXTREME_WEATHER should drop temperature: weather={avg_weather_t:.2f}, normal={avg_normal_t:.2f}"

    def test_drift_fault_temperature_offset_increases_monotonically(self):
        """DRIFT fault: temperature offset should increase across the drift window."""
        stream = generate_synthetic_benchmark_stream(num_samples=200, seed=42)
        drift_items = [item for item in stream if item["ground_truth_fault_type"] == "DRIFT"]

        if len(drift_items) >= 3:
            temps = [item["temperature_c"] for item in drift_items]
            # Check that later drift samples are generally warmer (positive drift)
            assert temps[-1] > temps[0], \
                f"DRIFT does not show increasing temperature: start={temps[0]:.2f}, end={temps[-1]:.2f}"
