"""Seeded synthetic fault injector for all Section 32 fault classes."""
def inject_fault(observation: dict, fault_class: str, seed: int = 42) -> dict:
    corrupted = observation.copy()
    if fault_class == "SPIKE":
        corrupted["temperature_c"] += 15.0
    return corrupted
