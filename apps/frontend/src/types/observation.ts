export interface ObservationIn {
  station_id: string;
  timestamp: string;
  temperature_c?: number;
  pressure_hpa?: number;
  humidity_rh?: number;
  t_availability?: string;
  p_availability?: string;
  rh_availability?: string;
}

export interface ObservationOut extends ObservationIn {
  id: number;
  created_at: string;
}
