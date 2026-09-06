"""SQLAlchemy model for device_token table (per-station API key auth)."""

import secrets
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.raw_observation import Base


class DeviceToken(Base):
    __tablename__ = "device_token"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    station_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(256), nullable=False, unique=True)
    label: Mapped[str | None] = mapped_column(String(128), nullable=True)  # e.g. "unit-01-field"
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    @staticmethod
    def generate_raw_token() -> str:
        """Generate a cryptographically secure 48-byte hex token string."""
        return secrets.token_hex(48)
