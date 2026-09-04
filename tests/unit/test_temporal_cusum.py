from app.pipeline.temporal.cusum import update_cusum

def test_cusum_no_drift():
    s_plus, s_minus, triggered = update_cusum(20.0, 20.0, 1.0, 0.0, 0.0)
    assert s_plus == 0.0
    assert s_minus == 0.0
    assert triggered is False

def test_cusum_drift_trigger():
    s_plus = 0.0
    s_minus = 0.0
    triggered = False
    for _ in range(10):
        s_plus, s_minus, triggered = update_cusum(28.0, 20.0, 1.0, s_plus, s_minus)
    assert triggered is True
