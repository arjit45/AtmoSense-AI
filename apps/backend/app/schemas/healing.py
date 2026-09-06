"""Pydantic schemas for healing audit."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class HealingAuditOut(BaseModel):
    station_id: str
    timestamp: datetime
    channel: str
    raw_value: Optional[float]
    trusted_value: Optional[float]
    delta: Optional[float]
    method: str
    confidence: float
