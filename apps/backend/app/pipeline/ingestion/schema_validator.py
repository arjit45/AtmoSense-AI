"""Layer 0: Pydantic-based packet validation."""
from pydantic import BaseModel, Field

class PacketSchema(BaseModel):
    station_id: str
    timestamp: str
    temperature_c: float = Field(default=None)
    pressure_hpa: float = Field(default=None)
    humidity_rh: float = Field(default=None)
