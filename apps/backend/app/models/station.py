"""SQLAlchemy model for station table (metadata registry)."""
from sqlalchemy import Column, String, Float, DateTime, func
from app.models.raw_observation import Base

class Station(Base):
    __tablename__ = "station"

    station_id = Column(String(64), primary_key=True)
    name = Column(String(128), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    elevation_m = Column(Float, nullable=False)
    status = Column(String(32), default="ACTIVE")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
