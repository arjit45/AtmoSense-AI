export interface Observation {
  id?: number;
  station_id: string;
  timestamp: string;
  temperature_c?: number | null;
  pressure_hpa?: number | null;
  humidity_rh?: number | null;
  t_availability?: string;
  p_availability?: string;
  rh_availability?: string;
  created_at?: string;
}

export interface TrustedObservationOut {
  id: number;
  station_id: string;
  timestamp: string;
  temperature_c?: number | null;
  pressure_hpa?: number | null;
  humidity_rh?: number | null;
  trusted_status: string;
  healing_method?: string | null;
  created_at: string;
}

export interface HealingAuditOut {
  station_id: string;
  timestamp: string;
  channel: string;
  raw_value?: number | null;
  trusted_value?: number | null;
  delta?: number | null;
  method: string;
  confidence: number;
}
