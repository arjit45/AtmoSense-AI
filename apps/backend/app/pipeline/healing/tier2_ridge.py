"""Tier 2 Self-Healing Engine: Causal Ridge Regression Imputation.

Uses temporal lag history and cross-channel physical correlations with L2-regularized
closed-form Ridge regression (X^T X + alpha*I)^(-1) X^T y to impute corrupted observations.
"""
from typing import List, Optional, Tuple

import numpy as np


def reconstruct_tier2_ridge(
    target_var: str,
    history_t: List[float],
    history_p: List[float],
    history_rh: List[float],
    alpha: float = 1.0,
) -> Tuple[Optional[float], float]:
    """Reconstructs missing parameter using multi-feature lag Ridge regression.

    Features include:
      - Lag 1 and Lag 2 of the target variable
      - Current auxiliary channel values (e.g. P and RH for Temperature)

    Returns:
        Tuple[reconstructed_val, tier_confidence]: (imputed_value, confidence in 0.0–1.0)
    """
    # Select primary target history and auxiliary channel histories
    if target_var == "temperature_c":
        y_hist = history_t
        aux_1 = history_p
        aux_2 = history_rh
    elif target_var == "pressure_hpa":
        y_hist = history_p
        aux_1 = history_t
        aux_2 = history_rh
    elif target_var == "humidity_rh":
        y_hist = history_rh
        aux_1 = history_t
        aux_2 = history_p
    else:
        return None, 0.0

    n = len(y_hist)
    if n < 3:
        return None, 0.0

    # For exactly 3 points, return mean of the 3 readings with baseline confidence 0.80
    if n == 3:
        recent = y_hist[-3:]
        return float(np.mean(recent)), 0.80

    # For 4 points, use AR(1) Ridge with analytical solution
    if n == 4:
        x = np.array(y_hist[:-1], dtype=np.float64)
        y = np.array(y_hist[1:], dtype=np.float64)
        x_mean = np.mean(x)
        y_mean = np.mean(y)
        x_c = x - x_mean
        y_c = y - y_mean
        denom = float(np.dot(x_c, x_c) + alpha)
        w = float(np.dot(x_c, y_c) / denom) if denom > 1e-9 else 0.8
        b = float(y_mean - w * x_mean)
        pred = float(w * y_hist[-1] + b)
        return pred, 0.75

    # For >= 5 points, construct multi-variable lag design matrix
    # X rows: [lag_1, lag_2, aux_1_curr, aux_2_curr, 1.0]
    min_len = min(len(y_hist), len(aux_1) if aux_1 else len(y_hist), len(aux_2) if aux_2 else len(y_hist))
    y_arr = np.array(y_hist[:min_len], dtype=np.float64)
    a1_arr = np.array(aux_1[:min_len], dtype=np.float64) if aux_1 else y_arr
    a2_arr = np.array(aux_2[:min_len], dtype=np.float64) if aux_2 else y_arr

    X_rows = []
    y_targets = []
    for i in range(2, min_len):
        X_rows.append([
            y_arr[i - 1],   # Lag 1
            y_arr[i - 2],   # Lag 2
            a1_arr[i],      # Aux 1
            a2_arr[i],      # Aux 2
            1.0,            # Bias / Intercept
        ])
        y_targets.append(y_arr[i])

    X = np.array(X_rows, dtype=np.float64)
    y_vec = np.array(y_targets, dtype=np.float64)

    # Ridge regularized normal equations: w = (X^T X + alpha * I)^(-1) X^T y
    d = X.shape[1]
    reg_matrix = alpha * np.eye(d)
    reg_matrix[-1, -1] = 0.0  # Do not regularize intercept bias term

    try:
        XtX = np.dot(X.T, X) + reg_matrix
        Xty = np.dot(X.T, y_vec)
        weights = np.linalg.solve(XtX, Xty)

        # Predict for next step: query vector using the most recent readings
        last_idx = min_len - 1
        query_vector = np.array([
            y_arr[last_idx],
            y_arr[last_idx - 1],
            a1_arr[last_idx],
            a2_arr[last_idx],
            1.0,
        ], dtype=np.float64)

        prediction = float(np.dot(query_vector, weights))

        # Evaluate in-sample R^2 for confidence
        y_pred = np.dot(X, weights)
        ss_res = float(np.sum((y_vec - y_pred) ** 2))
        ss_tot = float(np.sum((y_vec - np.mean(y_vec)) ** 2))
        r2 = 1.0 - (ss_res / (ss_tot + 1e-6))
        confidence = float(np.clip(max(0.60, r2), 0.60, 0.92))

        return prediction, confidence

    except (np.linalg.LinAlgError, ValueError):
        # Fallback to mean of last 3 readings if matrix inversion fails
        recent = y_hist[-3:]
        return float(np.mean(recent)), 0.65
