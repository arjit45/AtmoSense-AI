"""Application settings loaded from environment variables."""
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://atmosense:password@postgres:5432/atmosense"
    TEST_DATABASE_URL: str = "postgresql+asyncpg://atmosense:password@postgres_test:5432/atmosense_test"
    
    JWT_SECRET_KEY: str = "change_this_to_a_random_secret_key_in_production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_TTL_MINUTES: int = 15
    REFRESH_TOKEN_TTL_DAYS: int = 7
    
    WORKERS_COUNT: int = 2
    CRITICAL_QUEUE_MAXSIZE: int = 500
    SUSPICIOUS_QUEUE_MAXSIZE: int = 2000
    
    EDGE_TEMP_MIN: float = -80.0
    EDGE_TEMP_MAX: float = 60.0
    EDGE_PRESSURE_MIN: float = 300.0
    EDGE_PRESSURE_MAX: float = 1100.0
    EDGE_RH_MIN: float = 0.0
    EDGE_RH_MAX: float = 100.0
    
    CUSUM_K: float = 0.5
    CUSUM_H: float = 5.0
    CONFIDENCE_GATE_MIN: float = 0.70
    REGIONAL_OUTAGE_THRESHOLD: float = 0.4
    
    VARIOGRAM_REFRESH_INTERVAL_S: int = 3600
    OUTAGE_MONITOR_INTERVAL_S: int = 30
    HEALTH_UPDATER_INTERVAL_S: int = 300
    
    ENERGY_BASELINE_PACKET_BYTES: int = 512
    ENERGY_BASELINE_INTERVAL_S: int = 60
    
    ATMOSENSE_LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    RATE_LIMIT_DEVICE: str = "100/minute"
    RATE_LIMIT_USER: str = "300/minute"
    
    WS_MAX_CONNECTIONS_PER_IP: int = 10
    WS_HEARTBEAT_INTERVAL_S: int = 30

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
