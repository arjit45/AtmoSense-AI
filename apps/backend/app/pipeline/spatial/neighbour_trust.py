"""Trusted-neighbour filter and station_trust_score weightings."""
def filter_trusted_neighbours(neighbours: list, min_trust_score: float = 60.0) -> list:
    return [n for n in neighbours if n.get("trust_score", 100.0) >= min_trust_score]
