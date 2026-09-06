"""Tier 1 Self-Healing Engine: Terrain-Aware Ordinary Kriging Imputation.

Uses surrounding trusted neighbour station measurements, applies terrain elevation
lapse-rate correction, and interpolates reconstructed value.
"""
from typing import Any, Dict, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.pipeline.spatial.spatial_qc import spatial_qc


async def reconstruct_tier1_kriging(
    obs: Dict[str, Any], db: AsyncSession
) -> Tuple[Optional[float], float]:
    """Reconstructs missing or corrupted parameter using Tier 1 Spatial Ordinary Kriging.

    Returns:
        Tuple[reconstructed_val, tier_confidence]: (imputed_value, confidence)
    """
    spatial_ev = await spatial_qc(obs, db)

    if spatial_ev.neighbour_count > 0 and spatial_ev.kriging_estimate is not None:
        confidence = min(0.95, spatial_ev.spatial_score)
        return spatial_ev.kriging_estimate, confidence

    return None, 0.0
