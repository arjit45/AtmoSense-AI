"""Evidence quality scoring (quality_p, quality_t, quality_s, quality_d, quality_h)."""
from pydantic import BaseModel


class EvidenceQualityVector(BaseModel):
    quality_p: float = 1.0
    quality_t: float = 1.0
    quality_s: float = 1.0
    quality_d: float = 1.0
    quality_h: float = 1.0
