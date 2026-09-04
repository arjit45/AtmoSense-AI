"""SQLAlchemy model for trusted_observation table."""
from sqlalchemy import Column, BigInteger, String, Float, DateTime, func
from app.models.raw_observation import Base

class TrustedObservation(Base):
    __tablename__ = "trusted_observation"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    station_id = Column(String(64), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    temperature_c = Column(Float, nullable=True)
    pressure_hpa = Column(Float, nullable=True)
    humidity_rh = Column(Float, nullable=True)
    trusted_status = Column(String(32), nullable=False)
    healing_method = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
