"""SQLAlchemy model for qc_event table."""
from sqlalchemy import Column, BigInteger, String, Float, DateTime, JSON, func
from app.models.raw_observation import Base

class QCEvent(Base):
    __tablename__ = "qc_event"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    station_id = Column(String(64), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    observation_state = Column(String(32), nullable=False)
    weather_score = Column(Float, nullable=True)
    fault_score = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    fault_class = Column(String(64), nullable=True)
    evidence_vector = Column(JSON, nullable=True)
    attribution = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
