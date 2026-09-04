"""SQLAlchemy model for raw_observation table (immutable/append-only)."""
from sqlalchemy import Column, BigInteger, String, Float, DateTime, func
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class RawObservation(Base):
    __tablename__ = "raw_observation"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    station_id = Column(String(64), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    temperature_c = Column(Float, nullable=True)
    pressure_hpa = Column(Float, nullable=True)
    humidity_rh = Column(Float, nullable=True)
    t_availability = Column(String(16), default="COMPLETE")
    p_availability = Column(String(16), default="COMPLETE")
    rh_availability = Column(String(16), default="COMPLETE")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
