"""Post-healing physics constraint gate."""
from app.pipeline.physics.hard_constraints import validate_hard_constraints

def validate_healed_physics(healed_obs: dict) -> bool:
    return validate_hard_constraints(
        healed_obs.get("temperature_c"),
        healed_obs.get("pressure_hpa"),
        healed_obs.get("humidity_rh")
    )
