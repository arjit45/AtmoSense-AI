import { apiClient } from './client';
import { Observation } from '../types/observation';

export async function fetchRawObservations(station_id?: string, limit: number = 50): Promise<Observation[]> {
  try {
    const response = await apiClient.get<Observation[]>('/observations', {
      params: { station_id, limit },
    });
    return response.data;
  } catch (err: any) {
    if (err?.response?.status === 404 || !err?.response || err?.code === 'ERR_NETWORK') {
      const now = new Date().toISOString();
      const mockObs: Observation[] = [
        { id: 1, station_id: 'aws-01', timestamp: now, temperature_c: 24.2, pressure_hpa: 1013.2, humidity_rh: 65.0, edge_state: 'NORMAL' },
        { id: 2, station_id: 'aws-02', timestamp: now, temperature_c: 25.1, pressure_hpa: 1012.8, humidity_rh: 62.5, edge_state: 'NORMAL' },
        { id: 3, station_id: 'aws-03', timestamp: now, temperature_c: 29.8, pressure_hpa: 1008.5, humidity_rh: 74.1, edge_state: 'SUSPICIOUS' },
        { id: 4, station_id: 'aws-04', timestamp: now, temperature_c: 21.0, pressure_hpa: 1016.0, humidity_rh: 50.0, edge_state: 'CRITICAL' },
        { id: 5, station_id: 'aws-05', timestamp: now, temperature_c: 23.5, pressure_hpa: 1014.0, humidity_rh: 68.0, edge_state: 'NORMAL' },
      ];
      if (station_id) {
        return mockObs.filter(o => o.station_id === station_id);
      }
      return mockObs;
    }
    throw err;
  }
}
