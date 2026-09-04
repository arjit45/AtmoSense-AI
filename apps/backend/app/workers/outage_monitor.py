"""Regional outage fraction tracking task."""
import asyncio

async def outage_monitor_loop():
    while True:
        await asyncio.sleep(30)
