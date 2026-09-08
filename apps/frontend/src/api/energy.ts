import { apiClient } from './client';
import { EnergyMetricsOut } from '../types/energy';

export async function fetchEnergyMetrics(station_id?: string): Promise<EnergyMetricsOut[]> {
  const response = await apiClient.get<EnergyMetricsOut[]>('/energy/metrics', {
    params: station_id ? { station_id } : undefined,
  });
  return Array.isArray(response.data) ? response.data : [response.data];
}
