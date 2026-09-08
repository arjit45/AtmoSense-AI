"""Pipeline dataclasses for evidence and overall orchestration results."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class PhysicsEvidence:
    """Evidence produced by the Layer 2 Physics & Thermodynamics Engine."""
    es_hpa: float = 0.0
    e_hpa: float = 0.0
    dew_point_c: float = 0.0
    wet_bulb_c: float = 0.0
    specific_humidity_q: float = 0.0
    air_density: float = 0.0
    barometric_p_sea_level_hpa: float = 0.0
    rh_expected: Optional[float] = None
    rh_residual: Optional[float] = None
    violations: List[str] = field(default_factory=list)
    is_valid: bool = True
    physics_score: float = 1.0

@dataclass
class TemporalEvidence:
    """Evidence produced by the Layer 3 Temporal Intelligence Engine."""
    z_score: float = 0.0
    cusum_sp: float = 0.0
    cusum_sm: float = 0.0
    persistence_score: float = 0.0
    cross_channel_coherence: float = 1.0
    change_point_detected: bool = False
    change_point_magnitude: float = 0.0
    temporal_score: float = 1.0

@dataclass
class SpatialEvidence:
    """Evidence produced by the Layer 4 Spatial Corroboration Engine."""
    spatial_residual: float = 0.0
    neighbour_count: int = 0
    spatial_score: float = 1.0
    kriging_estimate: Optional[float] = None
    kriging_variance: Optional[float] = None
    io_time_s: float = 0.0

@dataclass
class BehaviourEvidence:
    """Evidence produced by the Edge / Behaviour Engine."""
    freeze_flag: bool = False
    noise_score: float = 0.0
    behaviour_score: float = 1.0

@dataclass
class PipelineResult:
    """Final result of the central quality control pipeline."""
    station_id: str
    timestamp: datetime
    physics_evidence: PhysicsEvidence
    temporal_evidence: TemporalEvidence
    spatial_evidence: SpatialEvidence
    behaviour_evidence: BehaviourEvidence
    overall_score: float = 1.0
    state: str = "VALID"
    root_cause: str = "NONE"
    attribution: Dict[str, float] = field(default_factory=dict)
    confidence: float = 1.0
    corroboration_ambiguous: bool = False
    qc_latency_ms: float = 0.0

