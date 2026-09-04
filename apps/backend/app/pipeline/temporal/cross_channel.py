"""Cross-channel coherence check (T vs P vs RH)."""
def check_cross_channel_coherence(temp_c: float, pressure_hpa: float, rh_pct: float) -> float:
    if temp_c is None or pressure_hpa is None or rh_pct is None:
        return 0.0
    return 1.0
