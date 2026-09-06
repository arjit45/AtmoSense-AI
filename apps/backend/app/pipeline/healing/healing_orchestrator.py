"""Self-Healing Cascade Orchestrator.

Orchestrates confidence gate validation, 3-tier value reconstruction cascade,
and physical constraint projection.
"""

from dataclasses import dataclass
from typing import Any, Dict, List

from sqlalchemy.ext.asyncio import AsyncSession

from app.pipeline.healing.confidence_gate import evaluate_confidence_gate
from app.pipeline.healing.physics_projection import project_physics_constraints
from app.pipeline.healing.tier1_kriging import reconstruct_tier1_kriging
from app.pipeline.healing.tier2_ridge import reconstruct_tier2_ridge
from app.pipeline.healing.tier3_climatology import reconstruct_tier3_climatology
from app.pipeline.hypothesis.hypothesis_engine import HypothesisDecision


@dataclass
class HealingResult:
    reconstructed_obs: Dict[str, Any]
    tier_used: str  # "TIER_1_KRIGING" | "TIER_2_RIDGE" | "TIER_3_CLIMATOLOGY" | "NONE"
    healing_confidence: float  # [0.0, 1.0]
    is_healed: bool


async def execute_self_healing_cascade(
    obs: Dict[str, Any],
    hypothesis: HypothesisDecision,
    db: AsyncSession,
    history_t: List[float],
    history_p: List[float],
    history_rh: List[float],
    regional_outage_fraction: float = 0.0,
) -> HealingResult:
    """Executes Confidence Gate -> 3-Tier Cascade -> Physics Projection for faulted observation."""
    healed_obs = dict(obs)

    # 1. Evaluate Confidence Gate
    can_heal = evaluate_confidence_gate(
        hypothesis=hypothesis,
        regional_outage_fraction=regional_outage_fraction,
    )

    if not can_heal:
        return HealingResult(
            reconstructed_obs=healed_obs,
            tier_used="NONE",
            healing_confidence=0.0,
            is_healed=False,
        )

    # Determine target parameter to reconstruct (default temperature)
    temp_c = obs.get("temperature_c", 20.0)
    pressure_hpa = obs.get("pressure_hpa", 1013.25)
    humidity_rh = obs.get("humidity_rh", 60.0)

    # 2. Try Tier 1 Ordinary Kriging
    val_t1, conf_t1 = await reconstruct_tier1_kriging(obs, db)
    if val_t1 is not None and conf_t1 >= 0.70:
        temp_c = val_t1
        tier_used = "TIER_1_KRIGING"
        healing_conf = conf_t1
    else:
        # 3. Try Tier 2 Causal Ridge Regression
        val_t2, conf_t2 = reconstruct_tier2_ridge("temperature_c", history_t, history_p, history_rh)
        if val_t2 is not None:
            temp_c = val_t2
            tier_used = "TIER_2_RIDGE"
            healing_conf = conf_t2
        else:
            # 4. Fallback to Tier 3 Diurnal Climatology
            val_t3, conf_t3 = reconstruct_tier3_climatology("temperature_c")
            temp_c = val_t3
            tier_used = "TIER_3_CLIMATOLOGY"
            healing_conf = conf_t3

    # 5. Apply Physics Projection Gate
    proj_t, proj_p, proj_rh = project_physics_constraints(temp_c, pressure_hpa, humidity_rh)

    healed_obs["temperature_c"] = float(proj_t)
    healed_obs["pressure_hpa"] = float(proj_p)
    healed_obs["humidity_rh"] = float(proj_rh)

    return HealingResult(
        reconstructed_obs=healed_obs,
        tier_used=tier_used,
        healing_confidence=healing_conf,
        is_healed=True,
    )
