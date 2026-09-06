"""Hard physical constraints gate checking thermodynamic and operational physical limits."""
from typing import List, Optional

from app.pipeline.physics.thermodynamics import saturation_vapor_pressure_es, vapor_pressure_e


def validate_hard_constraints(
    temp_c: Optional[float],
    pressure_hpa: Optional[float],
    rh_pct: Optional[float]
) -> List[str]:
    """Evaluates physical hard constraints and returns a list of violation codes.
    An empty list indicates all physical constraints passed.
    """
    violations: List[str] = []

    if temp_c is None or pressure_hpa is None or rh_pct is None:
        violations.append("missing_value")
        return violations

    if not (-80.0 <= temp_c <= 60.0):
        violations.append("temp_out_of_range")

    if not (300.0 <= pressure_hpa <= 1100.0):
        violations.append("pressure_out_of_range")

    if not (0.0 <= rh_pct <= 100.0):
        violations.append("rh_out_of_range")

    e = vapor_pressure_e(temp_c, rh_pct)
    es = saturation_vapor_pressure_es(temp_c)

    if e > es + 1e-3:
        violations.append("supersaturation")

    if pressure_hpa <= e:
        violations.append("physical_implausibility_pressure")

    return violations

def is_valid_hard_constraints(
    temp_c: Optional[float],
    pressure_hpa: Optional[float],
    rh_pct: Optional[float]
) -> bool:
    """Convenience boolean helper. Returns True if zero physical violations found."""
    return len(validate_hard_constraints(temp_c, pressure_hpa, rh_pct)) == 0
