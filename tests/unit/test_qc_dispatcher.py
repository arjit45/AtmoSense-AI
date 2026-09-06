"""Unit tests for QCDispatcher priority queue load-shedding and metrics."""
import pytest
from app.workers.qc_dispatcher import QCDispatcher


@pytest.mark.asyncio
async def test_qc_dispatcher_enqueue_and_drain():
    """Verify priority draining and stats tracking."""
    dispatcher = QCDispatcher(critical_maxsize=10, suspicious_maxsize=10)

    # Enqueue 1 suspicious, 1 critical
    await dispatcher.put("SUSPICIOUS", {"obs_id": 1, "station_id": "ST1"})
    await dispatcher.put("CRITICAL", {"obs_id": 2, "station_id": "ST2"})

    stats = dispatcher.get_stats()
    assert stats["critical_size"] == 1
    assert stats["suspicious_size"] == 1
    assert stats["enqueued_critical"] == 1
    assert stats["enqueued_suspicious"] == 1
    assert stats["dropped_critical"] == 0

    # Draining should yield CRITICAL first
    first = await dispatcher.get()
    assert first["obs_id"] == 2

    second = await dispatcher.get()
    assert second["obs_id"] == 1


@pytest.mark.asyncio
async def test_qc_dispatcher_load_shedding():
    """Verify non-blocking load shedding when queue capacity is reached."""
    dispatcher = QCDispatcher(critical_maxsize=2, suspicious_maxsize=2)

    # Fill critical queue
    res1 = await dispatcher.put("CRITICAL", {"id": 1})
    res2 = await dispatcher.put("CRITICAL", {"id": 2})
    res3 = await dispatcher.put("CRITICAL", {"id": 3})  # Should be shed

    assert res1 is True
    assert res2 is True
    assert res3 is False

    stats = dispatcher.get_stats()
    assert stats["critical_size"] == 2
    assert stats["enqueued_critical"] == 2
    assert stats["dropped_critical"] == 1
