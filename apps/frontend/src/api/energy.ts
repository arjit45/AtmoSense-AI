import { apiClient } from './client';
import { EnergyMetricsOut } from '../types/energy';

export async function fetchEnergyMetrics(): Promise<EnergyMetricsOut[]> {
  const response = await apiClient.get<EnergyMetricsOut[]>('/energy/');
  return response.data;
}
