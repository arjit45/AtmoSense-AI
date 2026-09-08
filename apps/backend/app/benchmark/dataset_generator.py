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

    drift_accumulation = 0.0
    step_shift_offset = 0.0

    for i in range(num_samples):
        ts = base_time + timedelta(minutes=i * 5)
        hour = ts.hour

        # Normal diurnal cycle wave with continuous baseline Gaussian noise
        diurnal_temp = 4.0 * math.sin((hour - 8) * math.pi / 12.0)
        diurnal_rh = -10.0 * math.sin((hour - 8) * math.pi / 12.0)

        temp_c = base_temp + diurnal_temp + random.gauss(0, 0.4)
        pressure_hpa = base_pressure + random.gauss(0, 0.6)
        humidity_rh = max(10.0, min(100.0, base_rh + diurnal_rh + random.gauss(0, 1.0)))

        # Persistent step shift
        temp_c += step_shift_offset

        ground_truth_temp = round(temp_c, 2)
        label = "NORMAL"
        fault_type = "NONE"

        # Stochastic injection
        rand_val = random.random()

        if rand_val < 0.05:
            # 5% chance of SPIKE (sudden transient spike)
            spike_val = random.choice([6.5, 8.0, 10.5, 13.0])
            temp_c += spike_val
            label = "FAULT"
            fault_type = "SPIKE"
        elif rand_val < 0.10:
            # 5% chance of FREEZE (flatline anomaly)
            temp_c = 38.5
            label = "FAULT"
            fault_type = "FREEZE"
        elif rand_val < 0.15:
            # 5% chance of NOISE (high-frequency unphysical jitter)
            noise_offset = random.choice([-1.0, 1.0]) * random.uniform(4.5, 8.5)
            temp_c = max(-79.0, min(59.0, temp_c + noise_offset))
            label = "FAULT"
            fault_type = "NOISE"
        elif rand_val < 0.20:
            # 5% chance of EXTREME_WEATHER (Cold Front / Heat wave - physically consistent with RH & Pressure)
            if random.random() < 0.5:
                # Cold front
                temp_c -= 7.5
                pressure_hpa += 3.5
                humidity_rh = min(100.0, humidity_rh + 22.0)
            else:
                # Heat wave / Microburst
                temp_c += 7.0
                pressure_hpa -= 2.8
                humidity_rh = max(10.0, humidity_rh - 18.0)
            label = "EXTREME_WEATHER"
            fault_type = "NONE"
            ground_truth_temp = round(temp_c, 2)
        elif rand_val < 0.25:
            # 5% chance to start/accumulate DRIFT (gradual onset over observations)
            drift_accumulation += 1.2
            temp_c += drift_accumulation
            label = "FAULT"
            fault_type = "DRIFT"
        elif rand_val < 0.30:
            # 5% chance of STEP_SHIFT
            temp_c += random.choice([4.2, 5.8, 7.5])
            label = "FAULT"
            fault_type = "STEP_SHIFT"
        else:
            # If normal, decay drift
            drift_accumulation *= 0.90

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
                "ground_truth_temp": ground_truth_temp,
            }
        )

    return dataset
