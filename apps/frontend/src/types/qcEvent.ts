export interface EvidenceAttribution {
  physics: number;
  temporal: number;
  spatial: number;
  behaviour: number;
}

export interface PhysicsEvidence {
  valid: boolean;
  violations?: string[];
  magnus_sat_vapor_hpa?: number;
  dew_point_c?: number;
}

export interface TemporalEvidence {
  z_score?: number;
  persistence_score?: number;
  cusum_sp?: number;
  cusum_sm?: number;
  cross_channel_coherence?: number;
  change_point_detected?: boolean;
  corroboration_ambiguous?: boolean;
}

export interface SpatialEvidence {
  spatial_score?: number;
  spatial_residual?: number;
  kriging_confidence?: number;
  neighbour_count?: number;
}

export interface BehaviourEvidence {
  noise_score?: number;
  freeze_flag?: boolean;
}

export interface QCEventOut {
  id: number;
  raw_obs_id?: number;
  station_id: string;
  timestamp: string;
  anomaly_score: number;
  severity: 'NORMAL' | 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  observation_state: 'VALID' | 'SUSPECT' | 'FAULT' | 'RECONSTRUCTED' | 'UNRESOLVED' | 'DO_NOT_HEAL';
  root_cause?: string;
  fault_class?: string;
  confidence?: number;
  corroboration_ambiguous?: boolean;
  physics_evidence?: PhysicsEvidence;
  temporal_evidence?: TemporalEvidence;
  spatial_evidence?: SpatialEvidence;
  behaviour_evidence?: BehaviourEvidence;
  attribution?: EvidenceAttribution;
}
