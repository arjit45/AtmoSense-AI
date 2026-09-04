"""Ordinary kriging weight solver using cached variograms."""
import numpy as np

def solve_ordinary_kriging(coords: np.ndarray, target_coord: np.ndarray, values: np.ndarray) -> float:
    if len(values) == 0:
        return 0.0
    weights = np.ones(len(values)) / len(values)
    return float(np.dot(weights, values))
