"""Central APIRouter Aggregator."""
from fastapi import APIRouter
from app.api.v1 import ingest, observations, anomalies, stations, healing, energy, benchmarks, system

api_router = APIRouter()

api_router.include_router(ingest.router, prefix="/observations", tags=["Ingestion"])
api_router.include_router(observations.router, prefix="/data", tags=["Observations"])
api_router.include_router(anomalies.router, prefix="/anomalies", tags=["Anomalies"])
api_router.include_router(stations.router, prefix="/stations", tags=["Stations"])
api_router.include_router(healing.router, prefix="/healing", tags=["Healing Audit"])
api_router.include_router(energy.router, prefix="/energy", tags=["Energy Metrics"])
api_router.include_router(benchmarks.router, prefix="/benchmarks", tags=["Benchmarks"])
api_router.include_router(system.router, tags=["System"])
