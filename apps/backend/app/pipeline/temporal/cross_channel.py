"""Cross-channel physical coherence evaluation (Temperature vs Pressure vs Relative Humidity)."""
from typing import Optional


def check_cross_channel_coherence(
    temp_c: Optional[float],
    pressure_hpa: Optional[float],
    rh_pct: Optional[float],
    prev_temp_c: Optional[float] = None,
    prev_pressure_hpa: Optional[float] = None,
    prev_rh_pct: Optional[float] = None,
) -> float:
    """Evaluates cross-channel thermodynamic coherence between T, P, and RH.
    Returns a coherence score in [0.0, 1.0], where 1.0 = fully physical, <0.5 = anomalous.
    """
    if temp_c is None or pressure_hpa is None or rh_pct is None:
        return 1.0  # Cannot reject cross-channel without all parameters

    if prev_temp_c is None or prev_pressure_hpa is None or prev_rh_pct is None:
        return 1.0

    delta_t = temp_c - prev_temp_c
    delta_p = pressure_hpa - prev_pressure_hpa
    delta_rh = rh_pct - prev_rh_pct

    # Minor ambient noise fluctuations are baseline normal
    if abs(delta_t) <= 0.3 and abs(delta_rh) <= 1.0:
        return 1.0

    # Uncoupled single-channel jump: large temperature shift with stagnant/unresponsive RH
    if abs(delta_t) >= 2.0 and abs(delta_rh) <= 1.0:
        return 0.35

    # 1. Anti-correlated T and RH is the fundamental physical diurnal expectation
    if delta_t * delta_rh < 0:
        return 1.0  # T up + RH down OR T down + RH up = fully coherent

    # 2. Sudden T rise + RH rise without storm pressure drop (P drop) is suspicious
    if delta_t > 1.5 and delta_rh > 5.0 and delta_p >= -0.5:
        return 0.3  # Thermally and hydrologically conflicting spike

    # 3. Large T drop + RH drop without pressure rise is also suspicious
    if delta_t < -1.5 and delta_rh < -5.0 and delta_p <= 0.5:
        return 0.4

    return 0.8
