"""Hard physical constraints gate (RH in [0, 100], e <= es(T), P > e)."""
from app.pipeline.physics.thermodynamics import vapor_pressure_e, saturation_vapor_pressure_es

def validate_hard_constraints(temp_c: float, pressure_hpa: float, rh_pct: float) -> bool:
    if temp_c is None or pressure_hpa is None or rh_pct is None:
        return False
    if not (0.0 <= rh_pct <= 100.0):
        return False
    e = vapor_pressure_e(temp_c, rh_pct)
    es = saturation_vapor_pressure_es(temp_c)
    if e > es + 1e-3:
        return False
    if pressure_hpa <= e:
        return False
    return True
