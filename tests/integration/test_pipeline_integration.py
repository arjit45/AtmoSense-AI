import pytest
from app.pipeline.orchestrator import process_observation

@pytest.mark.asyncio
async def test_full_pipeline_smoke():
    obs = {"station_id": "AWS-101", "temperature_c": 25.0, "pressure_hpa": 1013.25, "humidity_rh": 50.0}
    res = await process_observation(obs)
    assert res["status"] == "PROCESSED"
