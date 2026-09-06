"""Seeded synthetic fault injector for all PRD Section 32 fault classes."""
import random
from typing import Any, Dict


def inject_fault(observation: Dict[str, Any], fault_class: str, seed: int = 42) -> Dict[str, Any]:
    """Injects a specified fault class into an observation telemetry packet.

    Supported fault_class values:
      - "SPIKE": Large single-channel instantaneous deviation (+15 °C)
      - "FREEZE": Stuck constant value (fixed 22.5 °C)
      - "DRIFT": Monotonic upward drift (+4.5 °C)
      - "NOISE": High-frequency variance (Gaussian noise sigma=3.0)
      - "PHYSICS_VIOLATION": Exceeds physical bounds (95 °C)
      - "STEP_SHIFT": Level shift step change (+10 °C)
    """
    random.seed(seed)
    corrupted = dict(observation)
    curr_temp = corrupted.get("temperature_c", 20.0)

    if fault_class == "SPIKE":
        corrupted["temperature_c"] = round(curr_temp + 15.0, 2)
        corrupted["edge_state"] = "CRITICAL"
    elif fault_class == "FREEZE":
        corrupted["temperature_c"] = 22.5
        corrupted["edge_state"] = "SUSPICIOUS"
    elif fault_class == "DRIFT":
        corrupted["temperature_c"] = round(curr_temp + 4.5, 2)
        corrupted["edge_state"] = "SUSPICIOUS"
    elif fault_class == "NOISE":
        noise = random.gauss(0, 3.0)
        corrupted["temperature_c"] = round(curr_temp + noise, 2)
        corrupted["edge_state"] = "SUSPICIOUS"
    elif fault_class == "PHYSICS_VIOLATION":
        corrupted["temperature_c"] = 95.0
        corrupted["edge_state"] = "CRITICAL"
    elif fault_class == "STEP_SHIFT":
        corrupted["temperature_c"] = round(curr_temp + 10.0, 2)
        corrupted["edge_state"] = "SUSPICIOUS"

    return corrupted
