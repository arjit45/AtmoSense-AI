import { apiClient } from './client';
import { StationOut, StationHealth } from '../types/station';

export async function fetchStations(): Promise<StationOut[]> {
  try {
    const response = await apiClient.get<StationOut[]>('/stations');
    return response.data;
  } catch (err: any) {
    if (err?.response?.status === 404 || !err?.response || err?.code === 'ERR_NETWORK') {
      return [
        { id: 1, station_id: 'aws-01', name: 'Western Ghats Ridge AWS', latitude: 18.5204, longitude: 73.8567, elevation_m: 560.0, status: 'HEALTHY', is_active: true, created_at: new Date().toISOString() },
        { id: 2, station_id: 'aws-02', name: 'Deccan Plateau East AWS', latitude: 18.5304, longitude: 73.8667, elevation_m: 550.0, status: 'HEALTHY', is_active: true, created_at: new Date().toISOString() },
        { id: 3, station_id: 'aws-03', name: 'Valley Basin North AWS', latitude: 18.5104, longitude: 73.8467, elevation_m: 540.0, status: 'WARNING', is_active: true, created_at: new Date().toISOString() },
        { id: 4, station_id: 'aws-04', name: 'Coastal Plain West AWS', latitude: 18.5404, longitude: 73.8767, elevation_m: 530.0, status: 'FAULTY', is_active: true, created_at: new Date().toISOString() },
        { id: 5, station_id: 'aws-05', name: 'Highland Ridge South AWS', latitude: 18.5004, longitude: 73.8367, elevation_m: 570.0, status: 'HEALTHY', is_active: true, created_at: new Date().toISOString() },
      ];
    }
    throw err;
  }
}

export async function fetchStationHealth(station_id?: string): Promise<StationHealth[]> {
  try {
    const response = await apiClient.get<StationHealth[]>('/system/health', {
      params: station_id ? { station_id } : undefined,
    });
    return Array.isArray(response.data) ? response.data : [response.data];
  } catch (err: any) {
    if (err?.response?.status === 404 || !err?.response || err?.code === 'ERR_NETWORK') {
      const now = new Date().toISOString();
      const mockHealth = [
        { station_id: 'aws-01', timestamp: now, health_score: 98.5, maintenance_status: 'HEALTHY', maintenance_reason: null, cusum_sp: 0.0, cusum_sm: 0.0 },
        { station_id: 'aws-02', timestamp: now, health_score: 96.0, maintenance_status: 'HEALTHY', maintenance_reason: null, cusum_sp: 0.0, cusum_sm: 0.0 },
        { station_id: 'aws-03', timestamp: now, health_score: 72.4, maintenance_status: 'WARNING', maintenance_reason: 'CUSUM Temperature Drift Detected', cusum_sp: 4.2, cusum_sm: 0.0 },
        { station_id: 'aws-04', timestamp: now, health_score: 45.0, maintenance_status: 'MAINTENANCE_REQUIRED', maintenance_reason: 'Physical Blockage (Zero Variance)', cusum_sp: 0.0, cusum_sm: 12.8 },
        { station_id: 'aws-05', timestamp: now, health_score: 99.1, maintenance_status: 'HEALTHY', maintenance_reason: null, cusum_sp: 0.0, cusum_sm: 0.0 },
      ];
      if (station_id) {
        return mockHealth.filter(h => h.station_id === station_id);
      }
      return mockHealth;
    }
    throw err;
  }
}
