"""Layer 9: Sensor Prognostics - Rolling Health Score Computation.

Computes multi-dimensional Sensor Health Score H in range [0.0, 100.0] based on:
  - CUSUM Drift Burden: Accumulated drift magnitude.
  - Anomaly Frequency: Rolling fraction of anomalous observations.
  - Spatial Residual Variance: Persistent disagreement with surrounding AWS network.
  - Reconstruction Frequency: High reliance on self-healing interpolation.
"""


def compute_health_score(
    cusum_sp: float = 0.0,
    cusum_sm: float = 0.0,
    anomaly_burden: float = 0.0,
    reconstruction_freq: float = 0.0,
    spatial_residual: float = 0.0,
) -> float:
    """Calculates composite Sensor Health Score in range [0.0, 100.0]."""
    # 1. CUSUM penalty: max CUSUM accumulator
    max_cusum = max(abs(cusum_sp), abs(cusum_sm))
    cusum_penalty = min(40.0, max_cusum * 5.0)

    # 2. Anomaly burden penalty (0.0 to 1.0 fraction)
    anomaly_penalty = min(30.0, anomaly_burden * 30.0)

    # 3. Reconstruction frequency penalty (0.0 to 1.0 fraction)
    reconstruction_penalty = min(20.0, reconstruction_freq * 20.0)

    # 4. Spatial residual penalty
    spatial_penalty = min(10.0, spatial_residual * 2.0)

    total_deduction = cusum_penalty + anomaly_penalty + reconstruction_penalty + spatial_penalty
    health_score = max(0.0, min(100.0, 100.0 - total_deduction))

    return float(health_score)
