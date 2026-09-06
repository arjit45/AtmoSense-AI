"""SQLAlchemy model for raw_observation table (immutable/append-only)."""

from datetime import datetime
from typing import Optional

from sqlalchemy import DDL, DateTime, Float, Integer, String, event, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


class RawObservation(Base):
    __tablename__ = "raw_observation"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    station_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    # Core meteorological channels
    temperature_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pressure_hpa: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    humidity_rh: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Per-channel availability axis (COMPLETE / PARTIAL / MISSING / OFFLINE)
    t_availability: Mapped[str] = mapped_column(String(16), default="COMPLETE")
    p_availability: Mapped[str] = mapped_column(String(16), default="COMPLETE")
    rh_availability: Mapped[str] = mapped_column(String(16), default="COMPLETE")

    # Edge gate escalation level (NORMAL / SUSPICIOUS / CRITICAL)
    edge_state: Mapped[str] = mapped_column(String(16), default="NORMAL", nullable=False)

    # Optional device metadata (PRD Section 3)
    device_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    firmware_version: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    battery_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    created_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


trigger_update_ddl = DDL(  # type: ignore[no-untyped-call]
    """
CREATE TRIGGER IF NOT EXISTS raw_observation_no_update
BEFORE UPDATE ON raw_observation
BEGIN
    SELECT RAISE(ABORT, 'raw_observation is immutable: UPDATE not permitted');
END;
"""
)

trigger_delete_ddl = DDL(  # type: ignore[no-untyped-call]
    """
CREATE TRIGGER IF NOT EXISTS raw_observation_no_delete
BEFORE DELETE ON raw_observation
BEGIN
    SELECT RAISE(ABORT, 'raw_observation is immutable: DELETE not permitted');
END;
"""
)

event.listen(
    RawObservation.__table__, "after_create", trigger_update_ddl.execute_if(dialect="sqlite")
)
event.listen(
    RawObservation.__table__, "after_create", trigger_delete_ddl.execute_if(dialect="sqlite")
)
