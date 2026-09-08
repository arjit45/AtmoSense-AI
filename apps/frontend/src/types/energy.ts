export interface EnergyMetricsOut {
  total_observations: number;
  heartbeat_packets: number;
  escalated_packets: number;
  estimated_transmitted_bytes: number;
  baseline_bytes: number;
  estimated_energy_joules: number;
  baseline_energy_joules: number;
  energy_savings_pct: number;
  transmission_reduction_pct: number;
  // Per-packet detail
  packet_size_bytes_single: number;
  energy_joules_single: number;
  baseline_energy_joules_single: number;
  energy_saved_pct_single: number;
}
