"""SQLAlchemy model for sensor_health table."""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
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


class SensorHealth(Base):
    __tablename__ = "sensor_health"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    station_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("station.station_id"), nullable=False, index=True
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    health_score: Mapped[float] = mapped_column(Float, nullable=False)  # 0.00 to 100.00
    cusum_sp: Mapped[float | None] = mapped_column(Float, default=0.0)
    cusum_sm: Mapped[float | None] = mapped_column(Float, default=0.0)
    anomaly_burden: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )  # rolling anomaly fraction
    reconstruction_freq: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )  # rolling reconstruction fraction
    spatial_residual: Mapped[float | None] = mapped_column(Float, nullable=True)
    maintenance_status: Mapped[str] = mapped_column(
        String(32), default="HEALTHY"
    )  # HEALTHY / MONITOR / WARNING / MAINTENANCE_REQUIRED / FAILED
    maintenance_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (Index("ix_sensor_health_station_id_timestamp", "station_id", "timestamp"),)
