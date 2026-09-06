"""QC worker pool process loop consuming queue packets."""

import asyncio
import logging

from app.db.engine import AsyncSessionLocal
from app.pipeline.orchestrator import process_observation
from app.workers.qc_dispatcher import qc_dispatcher

logger = logging.getLogger(__name__)


async def qc_worker_loop(worker_id: int) -> None:
    """Asynchronous worker loop draining observations from priority queues.

    Executes central QC orchestrator.
    """
    logger.info(f"Starting QC Worker #{worker_id}")
    while True:
        try:
            packet = await qc_dispatcher.get()
            edge_state = packet.get("edge_state", "SUSPICIOUS")

            async with AsyncSessionLocal() as db:
                await process_observation(packet, db)

            qc_dispatcher.task_done(edge_state)
        except asyncio.CancelledError:
            logger.info(f"QC Worker #{worker_id} shutdown request received")
            break
        except Exception as e:
            logger.error(f"Error in QC Worker #{worker_id}: {e}", exc_info=True)
            await asyncio.sleep(0.5)
