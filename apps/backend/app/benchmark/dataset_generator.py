"""Synthetic Benchmark Dataset Generator for AtmoSense AI Pipeline Validation.

Generates ground-truth labeled telemetry streams with injected:
  1. Sensor Faults: Spikes, Step Shifts, Sensor Freezes, CUSUM Drift, Noise.
  2. Genuine Extreme Weather Events: Microbursts, Cold Fronts, Storm Transitions.

Each record includes:
  - ground_truth_label:      "NORMAL" | "FAULT" | "EXTREME_WEATHER"
  - ground_truth_fault_type: "NONE" | "SPIKE" | "FREEZE" | "DRIFT" | "NOISE" | "STEP_SHIFT"
  - ground_truth_temp:       The uncorrupted temperature value (for RMSE calculation
                              on healed FAULT samples).
"""
import math
import random
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List


def generate_synthetic_benchmark_stream(
    num_samples: int = 100,
    station_id: str = "benchmark-aws-01",
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """Generates synthetic telemetry stream with ground-truth labels."""
    random.seed(seed)
    base_time = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)

    dataset: List[Dict[str, Any]] = []

    base_temp = 25.0
    base_pressure = 1013.25
    base_rh = 60.0

    for i in range(num_samples):
        ts = base_time + timedelta(minutes=i * 5)
        hour = ts.hour

        # Normal diurnal cycle wave
        diurnal_temp = 4.0 * math.sin((hour - 8) * math.pi / 12.0)
        diurnal_rh = -10.0 * math.sin((hour - 8) * math.pi / 12.0)

        temp_c = base_temp + diurnal_temp + random.gauss(0, 0.2)
        pressure_hpa = base_pressure + random.gauss(0, 0.3)
        humidity_rh = max(10.0, min(100.0, base_rh + diurnal_rh + random.gauss(0, 0.5)))

        # ground_truth_temp is the clean physical temperature before fault injection
        ground_truth_temp = round(temp_c, 2)

        label = "NORMAL"
        fault_type = "NONE"

        # Inject Faults & Extreme Weather proportionally across sample range
        sample_pct = i / max(1, num_samples)

        if 0.15 <= sample_pct < 0.25:
            # Single-channel Spike: large instantaneous deviation
            temp_c += 15.0
            label = "FAULT"
            fault_type = "SPIKE"

        elif 0.35 <= sample_pct < 0.45:
            # Sensor Freeze: stuck at a fixed value
            temp_c = 22.5
            label = "FAULT"
            fault_type = "FREEZE"

        elif 0.45 <= sample_pct < 0.55:
            # Step Shift: sustained sudden level shift (+5.0°C per PRD Section 32)
            temp_c += 5.0
            label = "FAULT"
            fault_type = "STEP_SHIFT"

        elif 0.55 <= sample_pct < 0.65:
            # Genuine Extreme Weather: Cold Front
            # Rapid Temp Drop (-8°C) + Pressure Rise (+4 hPa) + RH Rise (+25%)
            temp_c -= 8.0
            pressure_hpa += 4.0
            humidity_rh = min(100.0, humidity_rh + 25.0)
            label = "EXTREME_WEATHER"
            fault_type = "NONE"
            # ground_truth_temp reflects the real physical drop (not a fault)
            ground_truth_temp = round(temp_c, 2)

        elif 0.75 <= sample_pct < 0.85:
            # CUSUM Drift: monotonic temperature increase (+1.5°C per reading per PRD Section 32)
            temp_c += 1.5 * (i - int(0.75 * num_samples))
            label = "FAULT"
            fault_type = "DRIFT"

        elif 0.88 <= sample_pct < 0.96:
            # High-frequency Noise: large random variance jitter (+/- 5 to 9°C per PRD Section 32)
            noise_offset = random.choice([-1.0, 1.0]) * random.uniform(5.0, 9.0)
            # Clamp to physical range to avoid false CRITICAL range violations
            temp_c = max(-79.0, min(59.0, temp_c + noise_offset))
            label = "FAULT"
            fault_type = "NOISE"

        dataset.append(
            {
                "obs_id": i + 1,
                "station_id": station_id,
                "timestamp": ts.isoformat(),
                "temperature_c": float(round(temp_c, 2)),
                "pressure_hpa": float(round(pressure_hpa, 2)),
                "humidity_rh": float(round(humidity_rh, 2)),
                "edge_state": "NORMAL",
                "ground_truth_label": label,
                "ground_truth_fault_type": fault_type,
                "ground_truth_temp": ground_truth_temp,   # Clean reference value for RMSE
            }
        )

    return dataset
