"""QC worker pool process loop consuming queue packets."""
import asyncio

async def qc_worker_loop(worker_id: int):
    while True:
        await asyncio.sleep(1)
