"""Layer 2: Physics QC orchestrator.

Evaluates thermodynamics, counterfactuals, and hard physical constraints.
"""

from typing import Any, Dict, Optional

from app.pipeline.physics.hard_constraints import validate_hard_constraints
from app.pipeline.physics.moisture_counterfactual import compute_expected_rh, compute_rh_residual
from app.pipeline.physics.thermodynamics import (
    air_density,
    barometric_pressure_sea_level,
    dew_point_c,
    saturation_vapor_pressure_es,
    specific_humidity_q,
    vapor_pressure_e,
    wet_bulb_temperature_c,
)
from app.pipeline.results import PhysicsEvidence


def _to_float(val: Any) -> Optional[float]:
    """Safely converts input value to float or returns None."""
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


async def physics_qc(
    obs: Dict[str, Any], prev_obs: Optional[Dict[str, Any]] = None
) -> PhysicsEvidence:
    """Orchestrates physics and thermodynamic calculations for a single observation packet."""
    raw_temp = obs.get("temperature_c") if obs.get("temperature_c") is not None else obs.get("t")
    raw_pressure = obs.get("pressure_hpa") if obs.get("pressure_hpa") is not None else obs.get("p")
    raw_rh = (
        obs.get("humidity_rh")
        if obs.get("humidity_rh") is not None
        else obs.get("rh_pct", obs.get("rh"))
    )
    raw_elevation = obs.get("elevation_m", obs.get("elevation", 0.0))

    temp_c = _to_float(raw_temp)
    pressure_hpa = _to_float(raw_pressure)
    rh_pct = _to_float(raw_rh)
    elevation_m = _to_float(raw_elevation) or 0.0

    violations = validate_hard_constraints(temp_c, pressure_hpa, rh_pct)
    is_valid = len(violations) == 0

    es_hpa = saturation_vapor_pressure_es(temp_c) if temp_c is not None else 0.0
    e_hpa = vapor_pressure_e(temp_c, rh_pct) if temp_c is not None and rh_pct is not None else 0.0
    dp_c = dew_point_c(temp_c, rh_pct) if temp_c is not None and rh_pct is not None else 0.0
    wb_c = (
        wet_bulb_temperature_c(temp_c, rh_pct, pressure_hpa or 1013.25)
        if temp_c is not None and rh_pct is not None
        else 0.0
    )
    q_kg_kg = (
        specific_humidity_q(temp_c, pressure_hpa, rh_pct)
        if temp_c is not None and pressure_hpa is not None and rh_pct is not None
        else 0.0
    )
    rho = (
        air_density(temp_c, pressure_hpa, rh_pct)
        if temp_c is not None and pressure_hpa is not None and rh_pct is not None
        else 0.0
    )
    p_sl = (
        barometric_pressure_sea_level(pressure_hpa, temp_c, elevation_m)
        if pressure_hpa is not None
        else 0.0
    )

    rh_exp: Optional[float] = None
    rh_res: Optional[float] = None

    if prev_obs is not None:
        raw_prev_temp = (
            prev_obs.get("temperature_c")
            if prev_obs.get("temperature_c") is not None
            else prev_obs.get("t")
        )
        raw_prev_rh = (
            prev_obs.get("humidity_rh")
            if prev_obs.get("humidity_rh") is not None
            else prev_obs.get("rh_pct", prev_obs.get("rh"))
        )
        prev_temp = _to_float(raw_prev_temp)
        prev_rh = _to_float(raw_prev_rh)
        if (
            prev_temp is not None
            and prev_rh is not None
            and temp_c is not None
            and rh_pct is not None
        ):
            rh_exp = compute_expected_rh(temp_c, prev_temp, prev_rh)
            rh_res = compute_rh_residual(rh_pct, rh_exp)

    # Compute physical plausibility score in [0.0, 1.0]
    score = 1.0
    if not is_valid:
        if (
            "temp_out_of_range" in violations
            or "pressure_out_of_range" in violations
            or "rh_out_of_range" in violations
        ):
            score = 0.0
        elif "supersaturation" in violations or "physical_implausibility_pressure" in violations:
            score = 0.1
        elif "missing_value" in violations:
            score = 0.5
        else:
            score = 0.2
    elif rh_res is not None:
        # Penalize large unexpected RH swings under conserved moisture assumption
        abs_res = abs(rh_res)
        if abs_res > 40.0:
            score = max(0.2, score - 0.5)
        elif abs_res > 20.0:
            score = max(0.5, score - 0.3)

    return PhysicsEvidence(
        es_hpa=float(es_hpa),
        e_hpa=float(e_hpa),
        dew_point_c=float(dp_c),
        wet_bulb_c=float(wb_c),
        specific_humidity_q=float(q_kg_kg),
        air_density=float(rho),
        barometric_p_sea_level_hpa=float(p_sl),
        rh_expected=rh_exp,
        rh_residual=rh_res,
        violations=violations,
        is_valid=is_valid,
        physics_score=float(score),
    )
