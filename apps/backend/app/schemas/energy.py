"""Pydantic schema for energy metrics."""
from pydantic import BaseModel


class EnergyMetricsOut(BaseModel):
    station_id: str
    normal_transmissions: int
    escalated_transmissions: int
    bytes_sent: int
    energy_saved_pct: float
