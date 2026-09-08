"""Synthetic Benchmark API Endpoints.

Provides live execution and performance validation endpoint for AtmoSense AI QC pipeline.
"""

from typing import Any, Dict

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt import get_db_session, require_role
from app.benchmark.evaluator import evaluate_benchmark_accuracy

router = APIRouter()


@router.post("/run", response_model=Dict[str, Any])
async def run_synthetic_benchmark(
    num_samples: int = Query(100, ge=10, le=500),
    db: AsyncSession = Depends(get_db_session),
    admin_user: Dict[str, Any] = Depends(require_role("admin")),
) -> Dict[str, Any]:
    """Executes synthetic benchmark accuracy evaluation and returns F1,
    preservation, and latency metrics.
    """
    metrics = await evaluate_benchmark_accuracy(db, num_samples=num_samples)
    return metrics
