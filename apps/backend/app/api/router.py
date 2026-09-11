"""Central APIRouter Aggregator.

FORWARD-COMPATIBILITY NOTE (Enterprise Auth / RBAC):
    Phase 3 adds user authentication (JWT). Phase 2 Enterprise adds Role-Based
    Access Control (RBAC).
    All protected routes use the standard FastAPI `Depends(get_current_user)` pattern.
    RBAC is added by injecting a `Depends(require_role("admin"))` dependency — no URL or
    router structure changes needed.

FORWARD-COMPATIBILITY NOTE (API Versioning):
    All routes are mounted under /api/v1 (enforced by main.py).
    Future API v2 changes: create app/api/v2/ and add a second include_router in main.py
    under prefix="/api/v2". Old v1 routes are preserved for backward compatibility.

FORWARD-COMPATIBILITY NOTE (Fleet Management):
    Future device fleet management routes (firmware OTA, device config push) will be added
    as a new fleet.router included here. No existing routes are affected.
"""

from fastapi import APIRouter

from app.api.v1 import (
    anomalies,
    auth,
    benchmarks,
    energy,
    healing,
    ingest,
    metrics,
    observations,
    stations,
    system,
)
from app.api.v1 import (
    websocket as ws,
)

api_router = APIRouter()

api_router.include_router(ingest.router, prefix="/observations", tags=["Ingestion"])
api_router.include_router(observations.router, prefix="/data", tags=["Observations"])
api_router.include_router(anomalies.router, prefix="/anomalies", tags=["Anomalies"])
api_router.include_router(stations.router, prefix="/stations", tags=["Stations"])
api_router.include_router(healing.router, prefix="/healing", tags=["Healing Audit"])
api_router.include_router(energy.router, prefix="/energy", tags=["Energy Metrics"])
api_router.include_router(benchmarks.router, prefix="/benchmarks", tags=["Benchmarks"])
api_router.include_router(system.router, tags=["System"])
api_router.include_router(metrics.router, tags=["Monitoring"])
api_router.include_router(ws.router, prefix="/ws", tags=["WebSocket"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
