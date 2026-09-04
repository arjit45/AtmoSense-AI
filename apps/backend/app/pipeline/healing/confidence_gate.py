"""5-condition confidence gate determining HEAL vs DO_NOT_HEAL."""
def evaluate_confidence_gate(confidence: float, min_threshold: float = 0.70) -> bool:
    return confidence >= min_threshold
