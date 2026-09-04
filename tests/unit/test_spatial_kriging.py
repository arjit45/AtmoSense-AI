import numpy as np
from app.pipeline.spatial.elevation_correction import lapse_rate_temperature
from app.pipeline.spatial.kriging import solve_ordinary_kriging

def test_lapse_rate_correction():
    # 1000m elevation gain should reduce temperature by 6.5°C
    t_corr = lapse_rate_temperature(25.0, 0.0, 1000.0)
    assert pytest.approx(t_corr, 0.01) == 18.5
import pytest

def test_kriging_solver():
    coords = np.array([[0, 0], [1, 1]])
    target = np.array([0.5, 0.5])
    values = np.array([20.0, 22.0])
    res = solve_ordinary_kriging(coords, target, values)
    assert res == 21.0
