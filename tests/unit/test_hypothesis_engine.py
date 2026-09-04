from app.pipeline.hypothesis.hypothesis_engine import evaluate_hypothesis

def test_evaluate_hypothesis():
    res = evaluate_hypothesis({})
    assert "decision" in res
    assert "weather_score" in res
