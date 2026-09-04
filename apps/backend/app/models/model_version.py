"""SQLAlchemy model for model_version table (provenance)."""
from sqlalchemy import Column, BigInteger, String, DateTime, JSON, func
from app.models.raw_observation import Base

class ModelVersion(Base):
    __tablename__ = "model_version"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    version_tag = Column(String(64), nullable=False)
    git_sha = Column(String(40), nullable=False)
    metrics_snapshot = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
