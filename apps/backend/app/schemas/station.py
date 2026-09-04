"""Pydantic schemas for station registry."""
from datetime import datetime
from pydantic import BaseModel

class StationOut(BaseModel):
    station_id: str
    name: str
    latitude: float
    longitude: float
    elevation_m: float
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
