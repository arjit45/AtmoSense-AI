"""Layer 3: Temporal QC orchestrator.

Evaluates z-score, CUSUM drift, persistence, and cross-channel coherence.
"""

from typing import Any, Dict, List, Optional

import numpy as np

from app.pipeline.results import TemporalEvidence
from app.pipeline.temporal.central_zscore import compute_central_zscore
from app.pipeline.temporal.change_point import detect_change_point
from app.pipeline.temporal.cross_channel import check_cross_channel_coherence
from app.pipeline.temporal.cusum import update_cusum
from app.pipeline.temporal.persistence import compute_persistence_score


def _to_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


async def temporal_qc(
    obs: Dict[str, Any],
    history_t: Optional[List[float]] = None,
    history_p: Optional[List[float]] = None,
    history_rh: Optional[List[float]] = None,
    cusum_state: Optional[Dict[str, float]] = None,
) -> TemporalEvidence:
    """Orchestrates temporal intelligence analysis for an incoming observation packet."""
    hist_t = history_t or []
    hist_p = history_p or []
    hist_rh = history_rh or []

    t_curr = _to_float(obs.get("temperature_c", obs.get("t")))
    p_curr = _to_float(obs.get("pressure_hpa", obs.get("p")))
    rh_curr = _to_float(obs.get("humidity_rh", obs.get("rh_pct", obs.get("rh"))))

    # 1. Compute robust Z-scores
    z_t = compute_central_zscore(hist_t, t_curr)
    z_p = compute_central_zscore(hist_p, p_curr)
    z_rh = compute_central_zscore(hist_rh, rh_curr)
    max_z = max(abs(z_t), abs(z_p), abs(z_rh))

    # 2. Update CUSUM on primary variable (Temperature)
    s_plus = cusum_state.get("s_plus", 0.0) if cusum_state else 0.0
    s_minus = cusum_state.get("s_minus", 0.0) if cusum_state else 0.0

    mean_t = float(np.mean(hist_t)) if hist_t else (t_curr or 0.0)
    std_t = float(np.std(hist_t)) if len(hist_t) > 1 else 1.0

    from app.config import settings

    cusum_k = cusum_state.get("k", settings.CUSUM_K) if cusum_state else settings.CUSUM_K
    cusum_h = cusum_state.get("h", settings.CUSUM_H) if cusum_state else settings.CUSUM_H

    sp_next, sm_next, drift_triggered = update_cusum(
        val=t_curr if t_curr is not None else mean_t,
        mean=mean_t,
        std=std_t,
        s_plus=s_plus,
        s_minus=s_minus,
        k=cusum_k,
        h=cusum_h,
    )

    # 3. Compute persistence score
    p_score_t = compute_persistence_score(hist_t, t_curr)
    p_score_rh = compute_persistence_score(hist_rh, rh_curr)
    persistence = max(p_score_t, p_score_rh)

    # 4. Compute cross-channel coherence
    prev_t = hist_t[-1] if hist_t else None
    prev_p = hist_p[-1] if hist_p else None
    prev_rh = hist_rh[-1] if hist_rh else None
    coherence = check_cross_channel_coherence(t_curr, p_curr, rh_curr, prev_t, prev_p, prev_rh)

    # 5. Compute change-point detection on temperature window
    full_window_t = list(hist_t)
    if t_curr is not None:
        full_window_t.append(t_curr)
    cp_detected, cp_mag = detect_change_point(full_window_t, K=settings.CHANGE_POINT_K)

    # 6. Composite temporal score in [0.0, 1.0]
    temp_score = 1.0
    if max_z > 4.0:
        temp_score -= 0.4
    elif max_z > 3.0:
        temp_score -= 0.2

    if drift_triggered:
        temp_score -= 0.3

    if cp_detected:
        temp_score -= 0.25

    if persistence > 0.8:
        temp_score -= 0.5
    elif persistence > 0.5:
        temp_score -= 0.2

    if coherence < 0.5:
        temp_score -= 0.3

    final_score = max(0.0, min(1.0, float(temp_score)))

    return TemporalEvidence(
        z_score=float(max_z),
        cusum_sp=float(sp_next),
        cusum_sm=float(sm_next),
        persistence_score=float(persistence),
        cross_channel_coherence=float(coherence),
        change_point_detected=bool(cp_detected),
        change_point_magnitude=float(cp_mag),
        temporal_score=float(final_score),
    )
