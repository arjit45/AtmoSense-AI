"""Asyncio priority queue dispatcher routing CRITICAL and SUSPICIOUS telemetry lanes.

FORWARD-COMPATIBILITY NOTE (Kafka/Redpanda):
    This module uses asyncio.Queue today. When MESSAGE_BROKER="kafka" is set in settings,
    replace the get/put calls with aiokafka producer/consumer logic targeting
    settings.KAFKA_TOPIC_CRITICAL and settings.KAFKA_TOPIC_SUSPICIOUS.
    The orchestrator and worker code remain completely unchanged.

    Drop-in swap pattern:
        class KafkaQCDispatcher(QCDispatcher):
            async def put(self, priority, packet):
                topic = (
                    settings.KAFKA_TOPIC_CRITICAL
                    if priority == "CRITICAL"
                    else settings.KAFKA_TOPIC_SUSPICIOUS
                )
                await kafka_producer.send(topic, value=packet)
            async def get(self):
                return await kafka_consumer.getone()
"""

import asyncio
from typing import Any, Dict


class QCDispatcher:
    """Priority queue dispatcher. Drains CRITICAL lane before SUSPICIOUS.

    Performs load shedding on overflow.
    """

    def __init__(self, critical_maxsize: int = 500, suspicious_maxsize: int = 2000):
        self.critical_queue: asyncio.Queue[Dict[str, Any]] = asyncio.Queue(maxsize=critical_maxsize)
        self.suspicious_queue: asyncio.Queue[Dict[str, Any]] = asyncio.Queue(
            maxsize=suspicious_maxsize
        )
        self.dropped_critical_count: int = 0
        self.dropped_suspicious_count: int = 0
        self.enqueued_critical_count: int = 0
        self.enqueued_suspicious_count: int = 0

    async def put(self, priority: str, packet: Dict[str, Any]) -> bool:
        """Dispatches an observation packet into the appropriate priority queue lane.
        Returns True if enqueued, False if dropped due to load shedding.
        """
        if priority == "CRITICAL":
            try:
                self.critical_queue.put_nowait(packet)
                self.enqueued_critical_count += 1
                return True
            except asyncio.QueueFull:
                self.dropped_critical_count += 1
                return False
        else:
            try:
                self.suspicious_queue.put_nowait(packet)
                self.enqueued_suspicious_count += 1
                return True
            except asyncio.QueueFull:
                self.dropped_suspicious_count += 1
                return False

    async def get(self) -> Dict[str, Any]:
        """Drains CRITICAL priority lane first. Falls back to SUSPICIOUS lane."""
        if not self.critical_queue.empty():
            return await self.critical_queue.get()
        if not self.suspicious_queue.empty():
            return await self.suspicious_queue.get()

        # Both empty — wait on whichever fires first
        done, pending = await asyncio.wait(
            [
                asyncio.create_task(self.critical_queue.get()),
                asyncio.create_task(self.suspicious_queue.get()),
            ],
            return_when=asyncio.FIRST_COMPLETED,
        )

        for task in pending:
            task.cancel()

        for task in done:
            return task.result()

        raise RuntimeError("Queue get failed unexpectedly")

    def task_done(self, priority: str) -> None:
        """Marks queue item task as done after processing."""
        if priority == "CRITICAL":
            self.critical_queue.task_done()
        else:
            self.suspicious_queue.task_done()

    def get_stats(self) -> Dict[str, Any]:
        """Returns statistics on current queue lengths and load shedding counts."""
        return {
            "critical_size": self.critical_queue.qsize(),
            "suspicious_size": self.suspicious_queue.qsize(),
            "dropped_critical": self.dropped_critical_count,
            "dropped_suspicious": self.dropped_suspicious_count,
            "enqueued_critical": self.enqueued_critical_count,
            "enqueued_suspicious": self.enqueued_suspicious_count,
        }


# Module-level singleton — swap this instance with KafkaQCDispatcher() when scaling
qc_dispatcher = QCDispatcher()
