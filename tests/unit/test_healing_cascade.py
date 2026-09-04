from app.pipeline.healing.confidence_gate import evaluate_confidence_gate

def test_confidence_gate():
    assert evaluate_confidence_gate(0.85, 0.70) is True
    assert evaluate_confidence_gate(0.50, 0.70) is False
