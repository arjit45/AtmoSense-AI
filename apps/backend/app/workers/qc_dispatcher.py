"""Asyncio priority queue dispatcher routing NORMAL/SUSPICIOUS/CRITICAL telemetry lanes."""
import asyncio

class QCDispatcher:
    def __init__(self):
        self.critical_queue = asyncio.Queue(maxsize=500)
        self.suspicious_queue = asyncio.Queue(maxsize=2000)

    async def put(self, priority: str, packet: dict):
        if priority == "CRITICAL":
            await self.critical_queue.put(packet)
        else:
            await self.suspicious_queue.put(packet)

qc_dispatcher = QCDispatcher()
