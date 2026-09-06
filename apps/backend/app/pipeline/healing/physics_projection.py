"""Physics Projection Gate for self-healing reconstructed values.

Validates that reconstructed parameter values obey physical boundary conditions:
  - Relative Humidity RH in [0.0, 100.0] %
  - Vapor pressure e <= Saturation vapor pressure es(T)
  - Atmospheric pressure P > Vapor pressure e
"""
from typing import Tuple

from app.pipeline.physics.thermodynamics import (
    saturation_vapor_pressure_es,
    vapor_pressure_e,
)


def project_physics_constraints(
    temp_c: float, pressure_hpa: float, humidity_rh: float
) -> Tuple[float, float, float]:
    """Projects reconstructed meteorology values onto physical plausibility manifold."""
    # 1. Clamp Relative Humidity RH to [0.0, 100.0]
    rh_proj = max(0.0, min(100.0, humidity_rh))

    # 2. Temperature sanity bounds
    t_proj = max(-80.0, min(60.0, temp_c))

    # 3. Pressure sanity bounds
    p_proj = max(300.0, min(1100.0, pressure_hpa))

    # 4. Vapor pressure consistency: e <= es(T)
    es = saturation_vapor_pressure_es(t_proj)
    e = vapor_pressure_e(t_proj, rh_proj)

    if e > es:
        # Saturation exceeded -> project RH to 100%
        rh_proj = 100.0

    return t_proj, p_proj, rh_proj
