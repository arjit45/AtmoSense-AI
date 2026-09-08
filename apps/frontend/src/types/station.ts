export interface StationOut {
  station_id: string;
  name: string;
  latitude: number;
  longitude: number;
  elevation_m: number;
  status: 'HEALTHY' | 'WARNING' | 'FAULTY' | 'OFFLINE' | 'UNRESOLVED' | 'MAINTENANCE_REQUIRED' | 'ACTIVE';
  created_at: string;
}

export interface StationHealth {
  station_id: string;
  health_score: number;
  cusum_sp: number;
  cusum_sm: number;
  maintenance_status: string;
  maintenance_reason?: string | null;
  timestamp: string;
}
