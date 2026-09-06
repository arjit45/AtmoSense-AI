"""Layer 1: Python mirror of the ESP32 fixed-point edge gate.

Orchestrates all 7 edge feature modules (A–G) and returns an EdgeResult
string: "NORMAL" | "SUSPICIOUS" | "CRITICAL".

This function is called by the QC orchestrator BEFORE the 4-layer
asyncio.gather so the computed edge signal flows into BehaviourEvidence,
replacing the blindly-trusted device-declared edge_state.

Design:
  - Checks run in ascending cost order.
  - First check to trigger CRITICAL returns immediately (short-circuit).
  - SUSPICIOUS is accumulated; all checks run before returning it.
  - Requires a rolling temperature history list to evaluate freeze/spike.
"""
import statistics
from typing import Any, Dict, List, Optional

from app.pipeline.edge.freeze_detector import is_frozen
from app.pipeline.edge.missingness import check_missingness
from app.pipeline.edge.range_check import check_range
from app.pipeline.edge.rate_of_change import check_rate_of_change
from app.pipeline.edge.robust_zscore import compute_robust_zscore
from app.pipeline.edge.rolling_median import compute_rolling_median_residual
from app.pipeline.edge.rolling_variance import compute_rolling_variance

# Thresholds mirroring fixed_point_qc.h constants (floating-point equivalents)
_TEMP_MIN = -80.0
_TEMP_MAX = 60.0
_PRESSURE_MIN = 300.0
_PRESSURE_MAX = 1100.0
_RH_MIN = 0.0
_RH_MAX = 100.0

_ROC_TEMP_SUSPICIOUS = 10.0          # °C / reading
_SPIKE_SUSPICIOUS_Z_MAD = 3.0        # |z_MAD| > 3 → suspicious
_SPIKE_CRITICAL_Z_MAD = 5.0          # |z_MAD| > 5 → critical
_FREEZE_WINDOW = 5
_FREEZE_MIN_VARIANCE = 1e-6          # Below this → frozen


def evaluate_edge_gate(
    packet: Dict[str, Any],
    history_t: Optional[List[float]] = None,
) -> str:
    """Evaluate all edge QC checks; return 'NORMAL', 'SUSPICIOUS', or 'CRITICAL'.

    Args:
        packet: Observation dict with keys temperature_c, pressure_hpa, humidity_rh,
                and optionally prev_temperature_c.
        history_t: Rolling list of recent temperature readings (oldest → newest).
                   Required for freeze and spike checks; treated as empty if absent.
    """
    hist = history_t or []

    t = packet.get("temperature_c", packet.get("t"))
    p = packet.get("pressure_hpa", packet.get("p"))
    rh = packet.get("humidity_rh", packet.get("rh_pct", packet.get("rh")))
    prev_t = packet.get("prev_temperature_c")

    worst = "NORMAL"

    def escalate(level: str) -> str:
        if level == "CRITICAL":
            return "CRITICAL"
        if level == "SUSPICIOUS" and worst != "CRITICAL":
            return "SUSPICIOUS"
        return worst

    # ── Check A: Physical range ───────────────────────────────────────────
    if t is not None and not check_range(t, _TEMP_MIN, _TEMP_MAX):
        return "CRITICAL"  # Hard violation — stop immediately
    if p is not None and not check_range(p, _PRESSURE_MIN, _PRESSURE_MAX):
        return "CRITICAL"
    if rh is not None and not check_range(rh, _RH_MIN, _RH_MAX):
        return "CRITICAL"

    # ── Check B: Missingness ──────────────────────────────────────────────
    core = {"temperature_c": t, "pressure_hpa": p, "humidity_rh": rh}
    if check_missingness(core):
        worst = escalate("SUSPICIOUS")

    # ── Check C: Rate of change ───────────────────────────────────────────
    if t is not None and prev_t is not None:
        roc = check_rate_of_change(t, prev_t, dt_seconds=1.0)  # dt=1 → °C/reading
        if roc > _ROC_TEMP_SUSPICIOUS:
            worst = escalate("SUSPICIOUS")

    # ── Check D: Rolling median residual (large residual = anomaly signal) ─
    if t is not None and len(hist) >= 3:
        residual = compute_rolling_median_residual(hist, t)
        if residual > _ROC_TEMP_SUSPICIOUS * 1.5:   # >15°C from recent median
            worst = escalate("SUSPICIOUS")

    # ── Check E: MAD robust z-score spike ────────────────────────────────
    if t is not None and len(hist) >= 4:
        med = statistics.median(hist[-10:])
        deviations = [abs(x - med) for x in hist[-10:]]
        mad = statistics.median(deviations) if deviations else 0.0
        z_mad = compute_robust_zscore(t, med, mad)
        z_abs = abs(z_mad)
        if z_abs > _SPIKE_CRITICAL_Z_MAD:
            return "CRITICAL"   # Extreme spike — stop immediately
        if z_abs > _SPIKE_SUSPICIOUS_Z_MAD:
            worst = escalate("SUSPICIOUS")

    # ── Check F: Rolling variance (very low var → possible freeze) ─────────
    if t is not None and len(hist) >= _FREEZE_WINDOW:
        var = compute_rolling_variance(hist[-_FREEZE_WINDOW:])
        if var < _FREEZE_MIN_VARIANCE:
            worst = escalate("SUSPICIOUS")   # freeze_detector will confirm below

    # ── Check G: Freeze detector (definitive stuck-value check) ──────────
    if t is not None and len(hist) >= _FREEZE_WINDOW:
        window = hist[-(_FREEZE_WINDOW - 1):] + [t]  # Include current reading
        if is_frozen(window, min_var=_FREEZE_MIN_VARIANCE):
            worst = escalate("SUSPICIOUS")

    return worst
