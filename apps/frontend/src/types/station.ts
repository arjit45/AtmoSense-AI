export interface StationOut {
  station_id: string;
  name: string;
  latitude: number;
  longitude: number;
  elevation_m: number;
  status: 'HEALTHY' | 'WARNING' | 'FAULTY' | 'OFFLINE' | 'UNRESOLVED' | 'MAINTENANCE_REQUIRED';
  created_at: string;
}

export interface StationHealth {
  station_id: string;
  health_score: number;
  rul_days: number;
  cusum_sp_accum: number;
  cusum_sm_accum: number;
  anomaly_burden: number;
  maintenance_status: 'HEALTHY' | 'WARNING' | 'URGENT_MAINTENANCE';
  updated_at: string;
}
