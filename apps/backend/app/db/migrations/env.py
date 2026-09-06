"""Alembic environment configuration script."""
import asyncio
import os
import sys
from logging.config import fileConfig
from typing import Any

from alembic import context
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import create_async_engine

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))
from app.config import settings
from app.models.device_token import DeviceToken  # noqa: F401
from app.models.model_version import ModelVersion  # noqa: F401
from app.models.qc_event import QCEvent  # noqa: F401
from app.models.raw_observation import Base
from app.models.sensor_health import SensorHealth  # noqa: F401
from app.models.station import Station  # noqa: F401
from app.models.trusted_observation import TrustedObservation  # noqa: F401
from app.models.user import User  # noqa: F401

config = context.config
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()

def do_run_migrations(connection: Any) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()

async def run_async_migrations() -> None:
    # Migrations use session-mode pooler (port 5432) — supports prepared statements.
    # The app uses transaction-mode pooler (port 6543) at runtime for scalability.
    migration_url = config.get_main_option("sqlalchemy.url")
    assert migration_url is not None  # set via set_main_option above
    migration_url = migration_url.replace(":6543/", ":5432/")
    connectable = create_async_engine(
        migration_url,
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()

def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
