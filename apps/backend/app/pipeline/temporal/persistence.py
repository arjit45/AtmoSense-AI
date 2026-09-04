"""Persistence / freeze duration scoring."""
def compute_persistence_score(history: list) -> float:
    if len(history) < 2:
        return 0.0
    return 1.0 if len(set(history)) == 1 else 0.0
