from app.pipeline.hypothesis.ml_classifier import classify_failure_mode

def test_classify_failure_mode():
    mode = classify_failure_mode([1.0, 0.0, 0.5])
    assert mode == "SENSOR_SPIKE"
