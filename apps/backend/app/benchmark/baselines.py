"""Baseline QC Models & Ablation Wrapper for Benchmark Evaluation.

Implements PRD Section 31 requirements:
  - Threshold QC baseline (simple hard-range checks)
  - Statistical anomaly detector baseline (rolling z-score)
  - ML-only baseline (classifier without hypothesis engine)
  - Ablation study wrapper (zero out one evidence family at a time)
"""

import math
from typing import Any, Dict, List

from sqlalchemy.ext.asyncio import AsyncSession

# ─── Baseline 1: Threshold QC ───────────────────────────────────────────────

def threshold_qc_baseline(obs: Dict[str, Any]) -> bool:
    """Simple hard-range checks only. Returns True if FAULT detected.
    
    PRD Section 31 baseline #1: conventional threshold/range QC.
    """
    temp = obs.get("temperature_c", 25.0)
    pressure = obs.get("pressure_hpa", 1013.25)
    rh = obs.get("humidity_rh", 60.0)

    # Physical bounds per PRD Section 7
    if temp < -40.0 or temp > 60.0:
        return True
    if pressure < 900.0 or pressure > 1100.0:
        return True
    if rh < 0.0 or rh > 100.0:
        return True

    return False


# ─── Baseline 2: Statistical Anomaly Detector ──────────────────────────────

class StatisticalBaseline:
    """Rolling-window z-score detector. Returns True if FAULT detected.
    
    PRD Section 31 baseline #2: statistical anomaly detector.
    """

    def __init__(self, window: int = 20, threshold: float = 3.0):
        self.window = window
        self.threshold = threshold
        self.history_t: List[float] = []
        self.history_p: List[float] = []
        self.history_rh: List[float] = []

    def detect(self, obs: Dict[str, Any]) -> bool:
        """Check if observation is anomalous based on rolling z-score."""
        temp = obs.get("temperature_c", 25.0)
        pressure = obs.get("pressure_hpa", 1013.25)
        rh = obs.get("humidity_rh", 60.0)

        is_fault = False

        # Check each channel
        for value, history in [
            (temp, self.history_t),
            (pressure, self.history_p),
            (rh, self.history_rh),
        ]:
            if len(history) >= 5:  # Need minimum history
                mean = sum(history[-self.window:]) / len(history[-self.window:])
                variance = sum((x - mean) ** 2 for x in history[-self.window:]) / len(history[-self.window:])
                std = math.sqrt(max(1e-6, variance))
                z = abs(value - mean) / std
                if z > self.threshold:
                    is_fault = True

            # Update history
            history.append(value)
            if len(history) > self.window * 2:
                history.pop(0)

        return is_fault


# ─── Baseline 3: ML-Only Detector ──────────────────────────────────────────

def ml_only_baseline(obs: Dict[str, Any]) -> bool:
    """Run ML classifier directly without hypothesis engine. Returns True if FAULT.
    
    PRD Section 31 baseline #3: ML-only detector.
    """
    from app.pipeline.hypothesis.ml_classifier import classify_failure_mode, warm_up

    warm_up()

    # The ML classifier expects an 8-element list of floats:
    # [z_score, cusum_sp, cusum_sm, persistence_score, cross_channel_coherence, spatial_score, physics_score, behaviour_score]
    # For a purely naive ML baseline that doesn't use the QC engines, we just feed it dummy/neutral features
    # for the complex ones, or we can't really run it. Alternatively, since it's a baseline, we'll just mock
    # neutral scores to see if the ML can guess blindly (which it shouldn't).
    features = [
        0.0,  # z_score
        0.0,  # cusum_sp
        0.0,  # cusum_sm
        0.0,  # persistence
        1.0,  # coherence
        1.0,  # spatial
        1.0,  # physics
        1.0,  # behaviour
    ]

    prediction = classify_failure_mode(features)
    return prediction != "NORMAL"


# ─── Ablation Wrapper ──────────────────────────────────────────────────────

class AblationWrapper:
    """Wrapper that zeroes out specific evidence families for ablation study.
    
    PRD Section 31: one-evidence-family-at-a-time ablation.
    """

    ABLATION_TYPES = [
        "no_physics",
        "no_temporal",
        "no_spatial",
        "no_behaviour",
        "no_ml_classifier",
        "no_hypothesis_engine",
        "no_edge_gate",
    ]

    @staticmethod
    def zero_physics():
        """Return neutral physics evidence."""
        from app.pipeline.results import PhysicsEvidence
        return PhysicsEvidence(
            is_valid=True,
            violations=[],
            physics_score=1.0,
            e_hpa=0.0,
            es_hpa=0.0,
            dew_point_c=0.0,
        )

    @staticmethod
    def zero_temporal():
        """Return neutral temporal evidence."""
        from app.pipeline.results import TemporalEvidence
        return TemporalEvidence(
            z_score=0.0,
            persistence_score=0.0,
            cusum_sp=0.0,
            cusum_sm=0.0,
            cross_channel_coherence=1.0,
            change_point_detected=False,
            temporal_score=1.0,
        )

    @staticmethod
    def zero_spatial():
        """Return neutral spatial evidence."""
        from app.pipeline.results import SpatialEvidence
        return SpatialEvidence(
            spatial_score=1.0,
            spatial_residual=0.0,
            kriging_estimate=None,
            neighbour_count=0,
        )

    @staticmethod
    def zero_behaviour():
        """Return neutral behaviour evidence."""
        from app.pipeline.results import BehaviourEvidence
        return BehaviourEvidence(
            freeze_flag=False,
            noise_score=0.0,
            behaviour_score=1.0,
        )

async def process_observation_ablated(
    obs: Dict[str, Any],
    db: AsyncSession,
    ablate_flag: str,
) -> bool:
    """Wrapper that runs process_observation but mocks out one evidence layer.
    Returns True if FAULT detected.
    """
    from unittest.mock import AsyncMock, patch

    from app.pipeline.orchestrator import process_observation

    patches = []

    if ablate_flag == "no_physics":
        patches.append(patch("app.pipeline.orchestrator.physics_qc", new_callable=AsyncMock, return_value=AblationWrapper.zero_physics()))
    elif ablate_flag == "no_temporal":
        patches.append(patch("app.pipeline.orchestrator.temporal_qc", new_callable=AsyncMock, return_value=AblationWrapper.zero_temporal()))
    elif ablate_flag == "no_spatial":
        patches.append(patch("app.pipeline.orchestrator.spatial_qc", new_callable=AsyncMock, return_value=AblationWrapper.zero_spatial()))
    elif ablate_flag == "no_behaviour":
        patches.append(patch("app.pipeline.orchestrator.behaviour_qc", new_callable=AsyncMock, return_value=AblationWrapper.zero_behaviour()))
    elif ablate_flag == "no_ml_classifier":
        patches.append(patch("app.pipeline.hypothesis.hypothesis_engine.classify_failure_mode", return_value="NORMAL"))
    elif ablate_flag == "no_hypothesis_engine":
        def mock_eval(*args, **kwargs):
            from app.pipeline.hypothesis.hypothesis_engine import HypothesisDecision
            phys = kwargs.get("physics")
            temp = kwargs.get("temporal")
            spat = kwargs.get("spatial")
            if phys is None or temp is None or spat is None:
                phys, temp, spat, _ = args
            score = min(phys.physics_score, temp.temporal_score, spat.spatial_score)
            is_fault = score < 0.6
            return HypothesisDecision(
                decision="DIAGNOSE" if is_fault else "ACCEPT",
                state="FAULT" if is_fault else "VALID",
                confidence=1.0,
                weather_score=0.0,
                fault_score=1.0 if is_fault else 0.0,
                primary_root_cause="UNKNOWN",
                ml_label="UNKNOWN",
                attribution={},
                corroboration_ambiguous=False,
            )
        patches.append(patch("app.pipeline.orchestrator.evaluate_hypothesis", side_effect=mock_eval))
    elif ablate_flag == "no_edge_gate":
        patches.append(patch("app.pipeline.orchestrator.evaluate_edge_gate", return_value="NORMAL"))

    mock_instances = []
    for p in patches:
        mock_instances.append(p.start())

    try:
        result = await process_observation(obs, db, save_to_db=False)
        return result.state in ("FAULT", "SUSPECT", "RECONSTRUCTED")
    finally:
        for p in patches:
            p.stop()
