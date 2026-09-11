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
    is_stuck_zero_variance: bool = False,
    is_range_violated: bool = False,
    cross_channel_incoherence: float = 0.0,
    noise_score: float = 0.0,
) -> float:
    """Calculates multi-metric composite Sensor Health Score in range [0.0, 100.0]."""
    # 1. Critical hardware failure penalties
    stuck_penalty = 50.0 if is_stuck_zero_variance else 0.0
    range_penalty = 40.0 if is_range_violated else 0.0

    # 2. CUSUM drift penalty (max CUSUM accumulator: up to 40.0 pts)
    max_cusum = max(abs(cusum_sp), abs(cusum_sm))
    cusum_penalty = min(40.0, max_cusum * 5.0)

    # 3. Anomaly burden & reconstruction penalties (0.0 to 1.0 fraction)
    anomaly_penalty = min(30.0, anomaly_burden * 30.0)
    reconstruction_penalty = min(20.0, reconstruction_freq * 20.0)

    # 4. Cross-channel incoherence & noise penalties
    incoherence_penalty = min(20.0, cross_channel_incoherence * 20.0)
    noise_penalty = min(15.0, noise_score * 15.0)

    # 5. Spatial residual penalty
    spatial_penalty = min(10.0, spatial_residual * 2.0)

    total_deduction = (
        stuck_penalty
        + range_penalty
        + cusum_penalty
        + anomaly_penalty
        + reconstruction_penalty
        + incoherence_penalty
        + noise_penalty
        + spatial_penalty
    )
    health_score = max(0.0, min(100.0, 100.0 - total_deduction))

    return float(health_score)

