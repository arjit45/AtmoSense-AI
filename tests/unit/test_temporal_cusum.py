import pytest
from app.pipeline.temporal.central_zscore import compute_central_zscore
from app.pipeline.temporal.cusum import update_cusum, reset_cusum
from app.pipeline.temporal.persistence import compute_persistence_score
from app.pipeline.temporal.cross_channel import check_cross_channel_coherence
from app.pipeline.temporal.temporal_qc import temporal_qc

def test_central_zscore_normal():
    history = [20.0, 21.0, 19.5, 20.5, 20.0, 19.8, 20.2]
    # Current value 20.0 is very close to median -> z-score ~ 0
    z = compute_central_zscore(history, 20.0)
    assert pytest.approx(z, abs=0.5) == 0.0

def test_central_zscore_outlier():
    history = [20.0, 21.0, 19.5, 20.5, 20.0, 19.8, 20.2]
    # Current value 30.0 is a strong outlier
    z = compute_central_zscore(history, 30.0)
    assert abs(z) > 4.0

def test_cusum_no_drift():
    s_plus, s_minus, triggered = update_cusum(20.0, 20.0, 1.0, 0.0, 0.0)
    assert s_plus == 0.0
    assert s_minus == 0.0
    assert triggered is False

def test_cusum_drift_trigger_and_reset():
    s_plus = 0.0
    s_minus = 0.0
    triggered = False
    for _ in range(10):
        s_plus, s_minus, triggered = update_cusum(28.0, 20.0, 1.0, s_plus, s_minus)
    assert triggered is True
    
    reset_state = reset_cusum()
    assert reset_state["s_plus"] == 0.0
    assert reset_state["s_minus"] == 0.0

def test_persistence_score_frozen():
    # Stream of identical values indicates a stuck/frozen sensor
    history = [22.0, 22.0, 22.0, 22.0, 22.0]
    score = compute_persistence_score(history, 22.0)
    assert score == 1.0

def test_persistence_score_varying():
    history = [20.0, 21.0, 22.0, 21.5, 20.5]
    score = compute_persistence_score(history, 23.0)
    assert score < 0.5

def test_cross_channel_coherence():
    # Coherent: T rises, RH drops
    coh_coherent = check_cross_channel_coherence(
        temp_c=26.0, pressure_hpa=1013.0, rh_pct=55.0,
        prev_temp_c=24.0, prev_pressure_hpa=1013.0, prev_rh_pct=65.0
    )
    assert coh_coherent == 1.0

    # Incoherent: T rises sharply + RH rises sharply without pressure drop
    coh_incoherent = check_cross_channel_coherence(
        temp_c=28.0, pressure_hpa=1013.5, rh_pct=75.0,
        prev_temp_c=24.0, prev_pressure_hpa=1013.0, prev_rh_pct=60.0
    )
    assert coh_incoherent < 0.5

@pytest.mark.asyncio
async def test_temporal_qc_orchestrator():
    obs = {"temperature_c": 25.0, "pressure_hpa": 1013.25, "humidity_rh": 60.0}
    hist_t = [24.0, 24.5, 25.0, 24.8, 25.1]
    hist_p = [1013.0, 1013.1, 1013.2, 1013.25, 1013.2]
    hist_rh = [65.0, 64.0, 62.0, 61.0, 60.5]
    
    evidence = await temporal_qc(obs, hist_t, hist_p, hist_rh)
    assert evidence.temporal_score > 0.8
    assert evidence.cross_channel_coherence == 1.0
    assert evidence.persistence_score < 0.5
