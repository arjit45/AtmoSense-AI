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
        { id: 1, station_id: 'aws-01', timestamp: now, temperature_c: 20.2, pressure_hpa: 868.5, humidity_rh: 78.0, edge_state: 'NORMAL' },
        { id: 2, station_id: 'aws-02', timestamp: now, temperature_c: 25.1, pressure_hpa: 948.8, humidity_rh: 62.5, edge_state: 'NORMAL' },
        { id: 3, station_id: 'aws-03', timestamp: now, temperature_c: 29.8, pressure_hpa: 944.5, humidity_rh: 74.1, edge_state: 'SUSPICIOUS' },
        { id: 4, station_id: 'aws-04', timestamp: now, temperature_c: 28.0, pressure_hpa: 1012.0, humidity_rh: 82.0, edge_state: 'CRITICAL' },
        { id: 5, station_id: 'aws-05', timestamp: now, temperature_c: 23.5, pressure_hpa: 947.0, humidity_rh: 68.0, edge_state: 'NORMAL' },
        { id: 6, station_id: 'aws-06', timestamp: now, temperature_c: 27.4, pressure_hpa: 1011.5, humidity_rh: 75.0, edge_state: 'NORMAL' },
        { id: 7, station_id: 'aws-07', timestamp: now, temperature_c: 26.8, pressure_hpa: 1012.2, humidity_rh: 80.0, edge_state: 'NORMAL' },
        { id: 8, station_id: 'aws-08', timestamp: now, temperature_c: 27.1, pressure_hpa: 1009.4, humidity_rh: 84.0, edge_state: 'NORMAL' },
        { id: 9, station_id: 'aws-09', timestamp: now, temperature_c: 24.6, pressure_hpa: 928.0, humidity_rh: 70.0, edge_state: 'SUSPICIOUS' },
        { id: 10, station_id: 'aws-10', timestamp: now, temperature_c: 28.5, pressure_hpa: 947.8, humidity_rh: 55.0, edge_state: 'NORMAL' },
      ];
      if (station_id) {
        return mockObs.filter(o => o.station_id === station_id);
      }
      return mockObs;
    }
    throw err;
  }
}
