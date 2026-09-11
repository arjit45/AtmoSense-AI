"""AtmoSense AI Central Server Entrypoint.

FORWARD-COMPATIBILITY NOTE (Kubernetes / HA):
    - WORKERS_COUNT env var maps directly to container replica count in K8s HPA.
      In a K8s deployment, set WORKERS_COUNT=1 and scale replicas horizontally instead.
    - Worker tasks are cleanly cancelled on SIGTERM, which is the standard K8s pod
      shutdown signal. FastAPI lifespan handles graceful shutdown automatically.

FORWARD-COMPATIBILITY NOTE (Kafka/Redpanda):
    - When MESSAGE_BROKER="kafka", replace qc_worker_loop with a Kafka consumer group
      worker. No lifespan change needed — just swap the worker function passed to
      asyncio.create_task().

FORWARD-COMPATIBILITY NOTE (OpenTelemetry):
    - Uncomment the OTEL instrumentation block below when OTEL_EXPORTER_ENDPOINT is set.
    - Trace spans will be emitted for every request and pipeline stage.
"""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.config import settings
from app.workers.qc_worker import qc_worker_loop
from app.workers.variogram_cache import variogram_cache_loop

logger = logging.getLogger(__name__)

# Future: Uncomment for OpenTelemetry distributed tracing
# if settings.OTEL_EXPORTER_ENDPOINT:
#     from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
#     from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
#     FastAPIInstrumentor.instrument_app(app)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage application lifecycle: start and stop QC and variogram background worker tasks."""
    if settings.ENV == "production" and (
        settings.JWT_SECRET_KEY == "change_this_to_a_random_secret_key_in_production"
        or len(settings.JWT_SECRET_KEY) < 32
    ):
        raise ValueError(
            "CRITICAL SECURITY ERROR: JWT_SECRET_KEY must be configured "
            "with a strong secret key (>32 chars) in production!"
        )

    # Warm up the ML failure-mode classifier BEFORE serving traffic: the
    # sklearn/joblib import chain costs seconds and must not land inside the
    # first observation's latency budget (P99 spike otherwise).
    from app.pipeline.hypothesis.ml_classifier import warm_up

    warm_up()

    logger.info(
        f"Initializing {settings.WORKERS_COUNT} QC workers and 1 Variogram worker "
        f"(broker={settings.MESSAGE_BROKER})..."
    )
    worker_tasks = [
        asyncio.create_task(qc_worker_loop(i + 1), name=f"qc-worker-{i+1}")
        for i in range(settings.WORKERS_COUNT)
    ]
    worker_tasks.append(asyncio.create_task(variogram_cache_loop(), name="variogram-cache-worker"))
    yield
    # Graceful shutdown — handles SIGTERM in K8s pods cleanly
    logger.info("Stopping background workers (graceful shutdown)...")
    for t in worker_tasks:
        t.cancel()
    await asyncio.gather(*worker_tasks, return_exceptions=True)
    logger.info("QC background workers stopped cleanly.")


from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address, default_limits=["120/minute"])

app = FastAPI(
    title="AtmoSense AI",
    description="AI/ML-Based Intelligent Anomaly Detection for Automatic Weather Stations",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")
