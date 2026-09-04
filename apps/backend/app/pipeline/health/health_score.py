"""Continuous 0-100 sensor health score trajectory calculation."""
def compute_health_score(cusum_s_plus: float, cusum_s_minus: float, error_rate: float) -> float:
    score = 100.0 - (cusum_s_plus + cusum_s_minus) * 5.0 - error_rate * 20.0
    return max(0.0, min(100.0, score))
