"""Async SQLAlchemy engine and session factory setup.

FORWARD-COMPATIBILITY NOTE (HA/DR Read Replicas):
    To add a read replica for high-availability query splitting:
        1. Add READ_REPLICA_DATABASE_URL to settings.
        2. Create a second engine: read_replica_engine =
           create_async_engine(settings.READ_REPLICA_DATABASE_URL, ...)
        3. Create ReadReplicaSessionLocal = async_sessionmaker(bind=read_replica_engine, ...)
        4. Use ReadReplicaSessionLocal for read-only endpoints (observations, anomalies, health).
        5. Keep AsyncSessionLocal for all writes (ingestion, QC, healing).

FORWARD-COMPATIBILITY NOTE (Kubernetes Secrets):
    In K8s deployments, DATABASE_URL is injected from a Kubernetes Secret via the
    standard environment variable mechanism. No code change is required.

FORWARD-COMPATIBILITY NOTE (Connection Pooling):
    statement_cache_size=0 & prepared_statement_cache_size=0 are required for PgBouncer / Supabase
    transaction mode poolers to prevent DuplicatePreparedStatementError across connection reuses.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings

connect_args = {}
if "postgresql" in settings.DATABASE_URL or "asyncpg" in settings.DATABASE_URL:
    connect_args = {
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
        "prepared_statement_name_func": lambda: f"__asyncpg_stmt_{uuid.uuid4().hex}__",
    }

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    future=True,
    connect_args=connect_args,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
