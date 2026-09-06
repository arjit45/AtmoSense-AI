import pytest
from app.pipeline.physics.thermodynamics import (
    saturation_vapor_pressure_es,
    vapor_pressure_e,
    dew_point_c,
    wet_bulb_temperature_c,
    specific_humidity_q,
    air_density,
    barometric_pressure_sea_level
)
from app.pipeline.physics.moisture_counterfactual import compute_expected_rh, compute_rh_residual
from app.pipeline.physics.hard_constraints import validate_hard_constraints, is_valid_hard_constraints
from app.pipeline.physics.physics_qc import physics_qc

def test_saturation_vapor_pressure_at_20c():
    # Hand-computed reference: es(20°C) ~ 23.37 hPa
    es = saturation_vapor_pressure_es(20.0)
    assert pytest.approx(es, abs=0.1) == 23.37

def test_saturation_vapor_pressure_at_0c():
    # es(0°C) ~ 6.112 hPa
    es = saturation_vapor_pressure_es(0.0)
    assert pytest.approx(es, abs=0.05) == 6.112

def test_vapor_pressure():
    # e at 20°C, 50% RH ~ 11.68 hPa
    e = vapor_pressure_e(20.0, 50.0)
    assert pytest.approx(e, abs=0.1) == 11.68

def test_dew_point():
    # Dew point at 20°C, 50% RH ~ 9.27°C
    dp = dew_point_c(20.0, 50.0)
    assert pytest.approx(dp, abs=0.5) == 9.27
    
    # Dew point at 100% RH should equal temp_c
    dp_100 = dew_point_c(25.0, 100.0)
    assert dp_100 == 25.0

def test_wet_bulb_temperature():
    # Wet-bulb temperature at 20°C, 50% RH ~ 13.7°C
    wb = wet_bulb_temperature_c(20.0, 50.0)
    assert pytest.approx(wb, abs=0.8) == 13.7

def test_specific_humidity():
    # Specific humidity at 25°C, 1013.25 hPa, 60% RH ~ 0.0119 kg/kg
    q = specific_humidity_q(25.0, 1013.25, 60.0)
    assert pytest.approx(q, abs=0.002) == 0.0119

def test_air_density():
    # Air density at 20°C, 1013.25 hPa, 50% RH ~ 1.20 kg/m³
    rho = air_density(20.0, 1013.25, 50.0)
    assert pytest.approx(rho, abs=0.05) == 1.205

def test_barometric_pressure_sea_level():
    # Station pressure 1000 hPa at 100m elevation ~ 1012 hPa sea level
    p0 = barometric_pressure_sea_level(1000.0, 15.0, 100.0)
    assert pytest.approx(p0, abs=2.0) == 1012.0

def test_moisture_counterfactual():
    rh_exp = compute_expected_rh(temp_c=30.0, prev_temp_c=25.0, prev_rh_pct=70.0)
    # When temp rises from 25°C to 30°C, saturation vapor pressure rises, so expected RH drops
    assert rh_exp < 70.0
    
    res = compute_rh_residual(rh_actual=50.0, rh_expected=rh_exp)
    assert res is not None
    assert pytest.approx(res, abs=0.1) == (50.0 - rh_exp)

def test_hard_constraints_happy_path():
    violations = validate_hard_constraints(25.0, 1013.25, 60.0)
    assert len(violations) == 0
    assert is_valid_hard_constraints(25.0, 1013.25, 60.0) is True

def test_hard_constraints_violations():
    violations_rh = validate_hard_constraints(25.0, 1013.25, 105.0)
    assert "rh_out_of_range" in violations_rh
    assert is_valid_hard_constraints(25.0, 1013.25, 105.0) is False

    violations_temp = validate_hard_constraints(95.0, 1013.25, 50.0)
    assert "temp_out_of_range" in violations_temp

    violations_p = validate_hard_constraints(20.0, 200.0, 50.0)
    assert "pressure_out_of_range" in violations_p

    violations_null = validate_hard_constraints(None, 1013.25, 50.0)
    assert "missing_value" in violations_null

@pytest.mark.asyncio
async def test_physics_qc_orchestrator():
    obs = {
        "temperature_c": 25.0,
        "pressure_hpa": 1013.25,
        "humidity_rh": 60.0,
        "elevation_m": 100.0
    }
    prev_obs = {
        "temperature_c": 24.0,
        "humidity_rh": 65.0
    }
    
    evidence = await physics_qc(obs, prev_obs)
    assert evidence.is_valid is True
    assert evidence.physics_score == 1.0
    assert evidence.dew_point_c > 0.0
    assert evidence.wet_bulb_c > 0.0
    assert evidence.rh_expected is not None
    assert evidence.rh_residual is not None
    assert len(evidence.violations) == 0
