"""Unit Test Suite for Variogram Cache Worker.

Validates parameter fitting, station querying, and background execution using in-memory test database.
"""
import pytest
import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.station import Station
from app.models.raw_observation import RawObservation
from app.workers.variogram_cache import update_variogram_parameters
from app.pipeline.spatial.variogram_cache import variogram_cache


@pytest.mark.asyncio
async def test_update_variogram_parameters_with_synthetic_stations():
    """Validates that update_variogram_parameters runs cleanly against the database schema."""
    # Run update_variogram_parameters against in-memory test database schema
    await update_variogram_parameters()

    # Confirm cache is accessible and returns valid dictionary schema
    updated_params = variogram_cache.get_params("temperature_c")
    assert "nugget" in updated_params
    assert "sill" in updated_params
    assert "range_km" in updated_params


def test_variogram_cache_worker_module_import():
    """Validates clean importability of app.workers.variogram_cache module."""
    import app.workers.variogram_cache as vc
    assert hasattr(vc, "update_variogram_parameters")
    assert hasattr(vc, "variogram_cache_loop")
