"""Conserved-moisture RH_expected counterfactual calculation and residual computation."""

from typing import Optional

from app.pipeline.physics.thermodynamics import saturation_vapor_pressure_es, vapor_pressure_e


def compute_expected_rh(temp_c: float, prev_temp_c: float, prev_rh_pct: float) -> float:
    """Computes expected RH under conserved moisture assumption."""
    if temp_c is None or prev_temp_c is None or prev_rh_pct is None:
        return 0.0
    e_prev = vapor_pressure_e(prev_temp_c, prev_rh_pct)
    es_current = saturation_vapor_pressure_es(temp_c)
    if es_current <= 0:
        return 0.0
    return min(100.0, max(0.0, (e_prev / es_current) * 100.0))


def compute_rh_residual(
    rh_actual: Optional[float], rh_expected: Optional[float]
) -> Optional[float]:
    """Computes signed RH residual (actual - expected)."""
    if rh_actual is None or rh_expected is None:
        return None
    return float(rh_actual - rh_expected)
