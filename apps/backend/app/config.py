"""Application settings loaded from environment variables.

FORWARD-COMPATIBILITY NOTE:
    All infrastructure connection strings, queue sizes, pipeline thresholds, and feature flags
    are loaded exclusively from environment variables via this Settings class. This means:

    - Swapping asyncio.Queue → Kafka/Redpanda:
        Add KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC_CRITICAL, KAFKA_TOPIC_SUSPICIOUS here.
        No other application code changes needed.

    - Kubernetes horizontal scaling:
        WORKERS_COUNT already maps directly to K8s replica count.
        DATABASE_URL and REDIS_URL are injection points for K8s secrets.

    - Full MLOps (MLflow, Vertex AI):
        Add MLFLOW_TRACKING_URI, MODEL_REGISTRY_URL here.
        ModelVersion table already supports artefact_path → swap local pkl → remote URI.

    - HA/DR:
        DATABASE_URL supports read replicas via PgBouncer or HAProxy URL injection.
        Add READ_REPLICA_DATABASE_URL for read-heavy query splitting.

    - Enterprise Security / mTLS:
        Add TLS_CERT_PATH, TLS_KEY_PATH, ALLOWED_ORIGINS, API_RATE_LIMIT_BACKEND here.
"""

import os
from typing import Any

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve .env path relative to this file so it works regardless of CWD
_ENV_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "..", ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_ENV_FILE, extra="ignore")

    # ── Database ─────────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://atmosense:password@postgres:5432/atmosense"
    TEST_DATABASE_URL: str = (
        "postgresql+asyncpg://atmosense:password@postgres_test:5432/atmosense_test"
    )
    # Future: READ_REPLICA_DATABASE_URL for HA/DR read-splitting

    # ── Auth & Security ───────────────────────────────────────────────────────
    ENV: str = "development"  # "development" | "production" | "testing"
    JWT_SECRET_KEY: str = "change_this_to_a_random_secret_key_in_production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_TTL_MINUTES: int = 1440
    REFRESH_TOKEN_TTL_DAYS: int = 7
    ALLOWED_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # ── Queue Infrastructure (asyncio.Queue → Kafka/Redpanda drop-in) ─────────
    # Set MESSAGE_BROKER=kafka and KAFKA_BOOTSTRAP_SERVERS to swap transports.
    MESSAGE_BROKER: str = "asyncio"  # "asyncio" | "kafka" | "redpanda"
    KAFKA_BOOTSTRAP_SERVERS: str = ""  # e.g. "kafka:9092"
    KAFKA_TOPIC_CRITICAL: str = "qc.critical"
    KAFKA_TOPIC_SUSPICIOUS: str = "qc.suspicious"
    KAFKA_CONSUMER_GROUP: str = "atmosense-qc-workers"

    WORKERS_COUNT: int = 2  # Maps 1:1 to K8s replica count
    CRITICAL_QUEUE_MAXSIZE: int = 500
    SUSPICIOUS_QUEUE_MAXSIZE: int = 2000

    # ── Pipeline Thresholds (never hardcoded in pipeline modules) ─────────────
    EDGE_TEMP_MIN: float = -80.0
    EDGE_TEMP_MAX: float = 60.0
    EDGE_PRESSURE_MIN: float = 300.0
    EDGE_PRESSURE_MAX: float = 1100.0
    EDGE_RH_MIN: float = 0.0
    EDGE_RH_MAX: float = 100.0

    CUSUM_K: float = 0.5
    CUSUM_H: float = 5.0
    CHANGE_POINT_K: float = 1.5
    PLATT_A: float = -2.5
    PLATT_B: float = 0.0
    CONFIDENCE_GATE_MIN: float = 0.70
    REGIONAL_OUTAGE_THRESHOLD: float = 0.4

    # ── Hypothesis Engine Fault Scoring (PRD §13 evidence weights) ────────────
    # Z-score fault term: ramps in above FAULT_Z_ONSET, saturates at +FAULT_Z_SPAN
    FAULT_Z_ONSET: float = 3.0
    FAULT_Z_SPAN: float = 3.0
    # Evidence weight for the z-score fault term (spatially gated, see scoring.py)
    FAULT_WEIGHT_Z: float = 0.30
    # Cross-channel incoherence fault weight (uncoupled single-channel jump)
    FAULT_WEIGHT_COHERENCE: float = 0.15
    # Change-point fault weight (sudden level shift on the temporal window)
    FAULT_WEIGHT_CHANGE_POINT: float = 0.15
    # Existing fault evidence weights (renormalised so total stays ≤ 1.0)
    FAULT_WEIGHT_PHYSICS: float = 0.30
    FAULT_WEIGHT_TEMPORAL: float = 0.30
    FAULT_WEIGHT_SPATIAL: float = 0.15
    FAULT_WEIGHT_BEHAVIOUR: float = 0.10
    # Spatial gating: z/coherence/change-point fault terms are damped to this
    # fraction when neighbours corroborate the reading (spatial_score ≥ 0.7),
    # protecting genuine extreme weather from false alarms (EWPR).
    SPATIAL_GATED_FAULT_DAMPING: float = 0.25
    SPATIAL_CORROBORATION_THRESHOLD: float = 0.70

    # ── Spatial Engine ────────────────────────────────────────────────────────
    SPATIAL_TEMPORAL_ALIGN_WINDOW_S: int = 900  # ±15 min neighbour alignment
    SPATIAL_MAX_NEIGHBOURS: int = 8
    VARIOGRAM_REFRESH_INTERVAL_S: int = 3600
    # Floor for the kriging std-dev used in spatial scoring. A tight neighbour
    # cluster (sub-0.5°C micro-variability) must not inflate disagreement scores:
    # a 1.5°C residual against ±0.4°C neighbours is ~4σ, not 1.5σ.
    SPATIAL_STD_DEV_FLOOR: float = 0.5

    # ── Background Worker Intervals ───────────────────────────────────────────
    OUTAGE_MONITOR_INTERVAL_S: int = 30
    HEALTH_UPDATER_INTERVAL_S: int = 300

    # ── MLOps / Model Registry (MLflow / Vertex AI drop-in) ──────────────────
    MODEL_ARTEFACT_DIR: str = "models/"  # Local fallback; swap to GCS/S3/MLflow URI
    MODEL_ARTEFACT_PATH: str = "apps/backend/models/failure_mode_classifier.pkl"
    MLFLOW_TRACKING_URI: str = ""  # Set to enable MLflow experiment tracking
    MODEL_REGISTRY_URL: str = ""  # Set to enable remote model registry

    # ── Energy ────────────────────────────────────────────────────────────────
    ENERGY_BASELINE_PACKET_BYTES: int = 512
    ENERGY_BASELINE_INTERVAL_S: int = 60

    # ── Observability & Logging ───────────────────────────────────────────────
    ATMOSENSE_LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # "json" for ELK/Grafana Loki, "text" for dev
    OTEL_EXPORTER_ENDPOINT: str = ""  # OpenTelemetry trace export (Jaeger/Tempo)

    # ── Rate Limiting ─────────────────────────────────────────────────────────
    RATE_LIMIT_DEVICE: str = "100/minute"
    RATE_LIMIT_USER: str = "300/minute"

    # ── WebSocket ─────────────────────────────────────────────────────────────
    WS_MAX_CONNECTIONS_PER_IP: int = 10
    WS_HEARTBEAT_INTERVAL_S: int = 30

    def model_post_init(self, __context: Any) -> None:
        if self.ENV != "testing":
            invalid_placeholders = {
                "change_this_to_a_random_secret_key_in_production",
                "YOUR_SECURE_32BYTE_SECRET_KEY_HERE",
                "",
            }
            if self.JWT_SECRET_KEY in invalid_placeholders or len(self.JWT_SECRET_KEY) < 32:
                raise ValueError(
                    "CRITICAL SECURITY ERROR: JWT_SECRET_KEY must be configured "
                    "with a secure 32+ byte secret key in .env!"
                )


settings = Settings()
