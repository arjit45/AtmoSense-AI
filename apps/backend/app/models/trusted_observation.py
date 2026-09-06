"""SQLAlchemy model for trusted_observation table."""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.raw_observation import Base


class TrustedObservation(Base):
    __tablename__ = "trusted_observation"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    raw_obs_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("raw_observation.id"), nullable=False, index=True
    )
    qc_event_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("qc_event.id"), nullable=True, index=True
    )
    station_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("station.station_id"), nullable=False, index=True
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    t_trusted: Mapped[float | None] = mapped_column(Float, nullable=True)
    p_trusted: Mapped[float | None] = mapped_column(Float, nullable=True)
    rh_trusted: Mapped[float | None] = mapped_column(Float, nullable=True)
    t_source: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )  # RAW / KRIGING / RIDGE / CLIMATOLOGY / IMPUTED
    p_source: Mapped[str | None] = mapped_column(String(20), nullable=True)
    rh_source: Mapped[str | None] = mapped_column(String(20), nullable=True)
    t_uncertainty: Mapped[float | None] = mapped_column(Float, nullable=True)
    p_uncertainty: Mapped[float | None] = mapped_column(Float, nullable=True)
    rh_uncertainty: Mapped[float | None] = mapped_column(Float, nullable=True)
    physics_validated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    reconstruction_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (Index("ix_trusted_obs_station_id_timestamp", "station_id", "timestamp"),)
