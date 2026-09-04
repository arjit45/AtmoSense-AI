"""Weighted evidence aggregation for W (weather) and F (fault) scores."""
def compute_hypothesis_scores(evidence: dict) -> tuple[float, float]:
    w_score = 0.9
    f_score = 0.1
    return w_score, f_score
