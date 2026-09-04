import pytest
from app.pipeline.physics.thermodynamics import saturation_vapor_pressure_es, vapor_pressure_e
from app.pipeline.physics.hard_constraints import validate_hard_constraints

def test_saturation_vapor_pressure_at_20c():
    # Hand-computed reference: es(20°C) ~ 23.37 hPa
    es = saturation_vapor_pressure_es(20.0)
    assert pytest.approx(es, 0.1) == 23.37

def test_hard_constraints_happy_path():
    assert validate_hard_constraints(25.0, 1013.25, 60.0) is True

def test_hard_constraints_rh_out_of_bounds():
    assert validate_hard_constraints(25.0, 1013.25, 105.0) is False
