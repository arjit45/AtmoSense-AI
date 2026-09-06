"""Pydantic schemas for observations."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ObservationIn(BaseModel):
    station_id: str
    timestamp: datetime
    temperature_c: Optional[float] = None
    pressure_hpa: Optional[float] = None
    humidity_rh: Optional[float] = None
    t_availability: Optional[str] = "COMPLETE"
    p_availability: Optional[str] = "COMPLETE"
    rh_availability: Optional[str] = "COMPLETE"

class ObservationOut(ObservationIn):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
