"""SQLAlchemy model for qc_event table."""

from datetime import datetime
from typing import Any, Dict

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.raw_observation import Base


class QCEvent(Base):
    __tablename__ = "qc_event"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    raw_obs_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("raw_observation.id"), nullable=False, index=True
    )
    station_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("station.station_id"), nullable=False, index=True
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    anomaly_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    severity: Mapped[str | None] = mapped_column(
        String(16), nullable=True
    )  # NORMAL / SUSPICIOUS / CRITICAL
    observation_state: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # VALID / SUSPECT / FAULT / RECONSTRUCTED / UNRESOLVED / DO_NOT_HEAL
    weather_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    fault_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    root_cause: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )  # spike / freeze / drift / noise / telemetry_loss / combined
    physics_evidence: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    temporal_evidence: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    spatial_evidence: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    behaviour_evidence: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    attribution: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    ml_label: Mapped[str | None] = mapped_column(String(32), nullable=True)
    ml_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    model_version_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        Index("ix_qc_event_station_id_timestamp", "station_id", "timestamp"),
        Index("ix_qc_event_observation_state_timestamp", "observation_state", "timestamp"),
        Index("ix_qc_event_severity_timestamp", "severity", "timestamp"),
    )
