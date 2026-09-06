"""Pydantic schemas for QC events and evidence chains."""
from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel


class QCEventOut(BaseModel):
    id: int
    station_id: str
    timestamp: datetime
    observation_state: str
    weather_score: Optional[float] = None
    fault_score: Optional[float] = None
    confidence: Optional[float] = None
    fault_class: Optional[str] = None
    evidence_vector: Optional[Dict[str, Any]] = None
    attribution: Optional[Dict[str, Any]] = None
    created_at: datetime

    class Config:
        from_attributes = True
