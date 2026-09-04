"""SQLAlchemy model for user table (auth)."""
from sqlalchemy import Column, BigInteger, String, DateTime, func
from app.models.raw_observation import Base

class User(Base):
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    hashed_password = Column(String(256), nullable=False)
    role = Column(String(32), default="VIEWER")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
