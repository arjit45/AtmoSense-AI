"""SQLAlchemy model for sensor_health table."""
from sqlalchemy import Column, BigInteger, String, Float, DateTime, JSON, func
from app.models.raw_observation import Base

class SensorHealth(Base):
    __tablename__ = "sensor_health"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    station_id = Column(String(64), nullable=False, index=True)
    channel = Column(String(16), nullable=False)
    health_score = Column(Float, nullable=False)
    cusum_s_plus = Column(Float, default=0.0)
    cusum_s_minus = Column(Float, default=0.0)
    risk_signals = Column(JSON, nullable=True)
    recommendation = Column(String(256), nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
