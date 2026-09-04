export interface EnergyMetricsOut {
  station_id: string;
  normal_transmissions: number;
  escalated_transmissions: number;
  bytes_sent: number;
  energy_saved_pct: number;
}
