"""Station Metadata & Health API Endpoints.

Provides endpoints for querying AWS station metadata, trust scores, and sensor health trajectories.
"""
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt import get_db_session, require_role
from app.models.sensor_health import SensorHealth
from app.models.station import Station

router = APIRouter()


class StationCreateRequest(BaseModel):
    station_id: str
    name: str
    latitude: float
    longitude: float
    elevation_m: float
    status: str = "ACTIVE"


@router.get("", response_model=List[Dict[str, Any]])
async def list_stations(
    db: AsyncSession = Depends(get_db_session),
    current_user: Dict[str, Any] = Depends(require_role("viewer")),
) -> List[Dict[str, Any]]:
    """Lists all registered AWS stations."""
    stmt = select(Station)
    res = await db.execute(stmt)
    stations = res.scalars().all()
    return [
        {
            "station_id": st.station_id,
            "name": st.name,
            "latitude": st.latitude,
            "longitude": st.longitude,
            "elevation_m": st.elevation_m,
            "status": st.status,
            "created_at": st.created_at.isoformat() if st.created_at else None,
        }
        for st in stations
    ]


from app.pipeline.spatial.spatial_qc import invalidate_station_loc_cache


class StationUpdateRequest(BaseModel):
    name: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    elevation_m: float | None = None
    status: str | None = None


@router.post("", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
async def register_station(
    req: StationCreateRequest,
    db: AsyncSession = Depends(get_db_session),
    admin_user: Dict[str, Any] = Depends(require_role("admin")),
) -> Dict[str, Any]:
    """Registers a new AWS station."""
    stmt = select(Station).where(Station.station_id == req.station_id)
    res = await db.execute(stmt)
    if res.scalars().first():
        raise HTTPException(status_code=400, detail="Station ID already registered")

    st = Station(
        station_id=req.station_id,
        name=req.name,
        latitude=req.latitude,
        longitude=req.longitude,
        elevation_m=req.elevation_m,
        status=req.status,
    )
    db.add(st)
    await db.commit()
    await db.refresh(st)
    invalidate_station_loc_cache(st.station_id)
    return {"message": "Station registered successfully", "station_id": st.station_id}


@router.patch("/{station_id}", response_model=Dict[str, Any])
async def update_station(
    station_id: str,
    req: StationUpdateRequest,
    db: AsyncSession = Depends(get_db_session),
    admin_user: Dict[str, Any] = Depends(require_role("admin")),
) -> Dict[str, Any]:
    """Updates station metadata and invalidates spatial location cache."""
    stmt = select(Station).where(Station.station_id == station_id)
    res = await db.execute(stmt)
    st = res.scalars().first()
    if not st:
        raise HTTPException(status_code=404, detail="Station not found")

    if req.name is not None:
        st.name = req.name
    if req.latitude is not None:
        st.latitude = req.latitude
    if req.longitude is not None:
        st.longitude = req.longitude
    if req.elevation_m is not None:
        st.elevation_m = req.elevation_m
    if req.status is not None:
        st.status = req.status

    await db.commit()
    await db.refresh(st)
    invalidate_station_loc_cache(station_id)
    return {"message": "Station updated successfully", "station_id": st.station_id}


@router.get("/{station_id}/health", response_model=Dict[str, Any])
async def get_station_health(
    station_id: str,
    db: AsyncSession = Depends(get_db_session),
    current_user: Dict[str, Any] = Depends(require_role("viewer")),
) -> Dict[str, Any]:
    """Returns current sensor health score and maintenance trajectory for a station."""
    stmt = (
        select(SensorHealth)
        .where(SensorHealth.station_id == station_id)
        .order_by(SensorHealth.timestamp.desc())
    )
    res = await db.execute(stmt)
    health = res.scalars().first()

    if not health:
        return {
            "station_id": station_id,
            "health_score": 100.0,
            "maintenance_status": "HEALTHY",
            "maintenance_reason": None,
        }

    return {
        "station_id": station_id,
        "health_score": health.health_score,
        "cusum_sp": health.cusum_sp,
        "cusum_sm": health.cusum_sm,
        "maintenance_status": health.maintenance_status,
        "maintenance_reason": health.maintenance_reason,
        "timestamp": health.timestamp.isoformat(),
    }
