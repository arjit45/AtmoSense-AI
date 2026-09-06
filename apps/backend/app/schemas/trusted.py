"""Pydantic schema for trusted observation output."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class TrustedObservationOut(BaseModel):
    id: int
    station_id: str
    timestamp: datetime
    temperature_c: Optional[float] = None
    pressure_hpa: Optional[float] = None
    humidity_rh: Optional[float] = None
    trusted_status: str
    healing_method: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
