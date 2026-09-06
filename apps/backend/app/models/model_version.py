"""SQLAlchemy model for model_version table (ML model provenance registry).

FORWARD-COMPATIBILITY NOTE (Full MLOps):
    artefact_path today stores a relative filesystem path (e.g. "models/ridge_T.pkl").
    To integrate with MLflow or Vertex AI Model Registry:
        - Set MODEL_REGISTRY_URL in settings.
        - artefact_path becomes a remote URI, e.g.:
            "mlflow://my-experiment/runs/abc123/artifacts/ridge_T.pkl"
            "gs://atmosense-models/production/ridge_T_v3.pkl"
        - The model loader in tier2_ridge.py reads this path and conditionally
          downloads from remote storage vs. local filesystem — no schema change needed.

    This table acts as the single source of truth for which model version is active,
    satisfying MLOps audit trail and reproducibility requirements.
"""

from sqlalchemy import JSON, Boolean, Column, DateTime, Integer, String, func

from app.models.raw_observation import Base


class ModelVersion(Base):
    __tablename__ = "model_version"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(64), nullable=True)  # "ridge_T", "rf_classifier", etc.
    version_tag = Column(String(32), nullable=False)  # Semantic version: "v1.2.0"
    git_sha = Column(String(40), nullable=False)  # Git commit SHA for reproducibility
    trained_at = Column(DateTime(timezone=True), nullable=True)
    data_status_filter = Column(String(16), default="VALID")  # VALID-only training filter
    metric_snapshot = Column(JSON, nullable=True)  # F1, RMSE, AUPRC at training time
    artefact_path = Column(String(512), nullable=True)  # Local path or remote URI (GCS/MLflow)
    is_active = Column(Boolean, default=False)  # Only one active version per model_name
    created_at = Column(DateTime(timezone=True), server_default=func.now())
