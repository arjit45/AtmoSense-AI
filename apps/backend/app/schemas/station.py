"""Pydantic schemas for station registry."""

from datetime import datetime

from pydantic import BaseModel, Field


class StationIn(BaseModel):
    station_id: str = Field(
        ...,
        min_length=3,
        max_length=64,
        description="Unique station identifier e.g. 'aws-mumbai-01'",
    )
    name: str = Field(..., min_length=2, max_length=128)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    elevation_m: float = Field(..., ge=-500.0, le=9000.0)


class StationOut(BaseModel):
    station_id: str
    name: str
    latitude: float
    longitude: float
    elevation_m: float
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    """Returned ONCE on token creation — store this securely, it cannot be retrieved again."""

    station_id: str
    token: str  # raw token — shown only at creation time
    label: str
    message: str = "Store this token securely. It will not be shown again."
