"""Pytest Configuration and Fixtures for AtmoSense AI.

Enforces Test Database Isolation by overriding DATABASE_URL before app module initialization,
preventing test runs from ever polluting live/production cloud databases.
Defaults to an in-memory SQLite database for offline test runs unless TEST_DATABASE_URL is set.
"""
import sys
import os

# --- CRITICAL: Set TEST_DATABASE_URL before any app module import ---
_TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "sqlite+aiosqlite:///:memory:"
)
os.environ["DATABASE_URL"] = _TEST_DB_URL
os.environ["ENV"] = "testing"

# Add 'apps/backend' directory to sys.path so 'app' is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'apps', 'backend')))

import pytest
import asyncio
from app.db.engine import engine
from app.models.raw_observation import Base


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    """Session-scoped fixture ensuring test database schema is bootstrapped once."""
    async def _init_db():
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
        except Exception:
            pass

    loop = asyncio.new_event_loop()
    loop.run_until_complete(_init_db())
    loop.close()
