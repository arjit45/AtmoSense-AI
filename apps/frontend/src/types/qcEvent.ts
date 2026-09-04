export interface QCEventOut {
  id: number;
  station_id: string;
  timestamp: string;
  observation_state: 'VALID' | 'SUSPECT' | 'FAULT' | 'RECONSTRUCTED' | 'UNRESOLVED' | 'DO_NOT_HEAL';
  weather_score?: number;
  fault_score?: number;
  confidence?: number;
  fault_class?: string;
  evidence_vector?: Record<string, any>;
  attribution?: Record<string, any>;
  created_at: string;
}
