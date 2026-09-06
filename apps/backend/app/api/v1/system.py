from typing import Any, Dict

from fastapi import APIRouter

from app.workers.qc_dispatcher import qc_dispatcher

router = APIRouter()

@router.get("/health")
async def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "queues": qc_dispatcher.get_stats()
    }

@router.get("/readiness")
async def readiness() -> Dict[str, Any]:
    return {"status": "ready"}

@router.get("/version")
async def version() -> Dict[str, Any]:
    return {"version": "1.0.0", "name": "AtmoSense AI"}
