"""Periodic background task for updating spatial variogram parameters."""
import asyncio

async def variogram_cache_loop():
    while True:
        await asyncio.sleep(3600)
