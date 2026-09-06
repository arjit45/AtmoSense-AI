"""Layer 0: Pydantic-based strict packet validation (PRD Section 3)."""
from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator

Availability = Literal["COMPLETE", "PARTIAL", "MISSING", "OFFLINE"]
EdgeState = Literal["NORMAL", "SUSPICIOUS", "CRITICAL"]


class PacketSchema(BaseModel):
    """Strict inbound observation schema — malformed packets → 422, never stored."""
    model_config = {"strict": False}

    timestamp: datetime
    temperature_c: Optional[float] = Field(default=None, ge=-100.0, le=100.0)
    pressure_hpa: Optional[float] = Field(default=None, ge=200.0, le=1200.0)
    humidity_rh: Optional[float] = Field(default=None, ge=0.0, le=100.0)

    t_availability: Availability = "COMPLETE"
    p_availability: Availability = "COMPLETE"
    rh_availability: Availability = "COMPLETE"

    edge_state: EdgeState = "NORMAL"

    # Optional device metadata
    device_id: Optional[str] = None
    firmware_version: Optional[str] = None
    battery_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)

    @field_validator("timestamp", mode="before")
    @classmethod
    def timestamp_must_exist(cls, v: Any) -> Any:
        if v is None:
            raise ValueError("timestamp is required")
        return v
