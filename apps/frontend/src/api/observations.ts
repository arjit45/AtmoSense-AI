import { apiClient } from './client';
import { Observation } from '../types/observation';

export async function fetchRawObservations(station_id?: string, limit: number = 50): Promise<Observation[]> {
  const response = await apiClient.get<Observation[]>('/observations', {
    params: { station_id, limit },
  });
  return response.data;
}
