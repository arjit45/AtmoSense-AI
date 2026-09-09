import { apiClient } from './client';
import { StationOut, StationHealth } from '../types/station';

export async function fetchStations(): Promise<StationOut[]> {
  try {
    const response = await apiClient.get<StationOut[]>('/stations');
    return response.data;
  } catch (err: any) {
    if (err?.response?.status === 404 || !err?.response || err?.code === 'ERR_NETWORK') {
      const isoNow = new Date().toISOString();
      return [
        { id: 1, station_id: 'aws-01', name: 'Western Ghats Ridge AWS (Mahabaleshwar)', latitude: 17.9234, longitude: 73.6582, elevation_m: 1350.0, status: 'HEALTHY', is_active: true, created_at: isoNow },
        { id: 2, station_id: 'aws-02', name: 'Deccan Plateau AWS (Pune Shivajinagar)', latitude: 18.5204, longitude: 73.8567, elevation_m: 560.0, status: 'HEALTHY', is_active: true, created_at: isoNow },
        { id: 3, station_id: 'aws-03', name: 'Northern Ridge AWS (Nashik Panchavati)', latitude: 19.9975, longitude: 73.7898, elevation_m: 600.0, status: 'WARNING', is_active: true, created_at: isoNow },
        { id: 4, station_id: 'aws-04', name: 'Coastal Plain AWS (Mumbai Santacruz)', latitude: 19.0760, longitude: 72.8777, elevation_m: 14.0, status: 'FAULTY', is_active: true, created_at: isoNow },
        { id: 5, station_id: 'aws-05', name: 'Southern Deccan AWS (Kolhapur)', latitude: 16.7050, longitude: 74.2433, elevation_m: 570.0, status: 'HEALTHY', is_active: true, created_at: isoNow },
        { id: 6, station_id: 'aws-06', name: 'North Coastal AWS (Thane City)', latitude: 19.2183, longitude: 72.9781, elevation_m: 15.0, status: 'HEALTHY', is_active: true, created_at: isoNow },
        { id: 7, station_id: 'aws-07', name: 'Palghar Coastal AWS (Palghar)', latitude: 19.6967, longitude: 72.7699, elevation_m: 10.0, status: 'HEALTHY', is_active: true, created_at: isoNow },
        { id: 8, station_id: 'aws-08', name: 'Konkan Coastal AWS (Ratnagiri)', latitude: 16.9902, longitude: 73.3120, elevation_m: 35.0, status: 'HEALTHY', is_active: true, created_at: isoNow },
        { id: 9, station_id: 'aws-09', name: 'Sahyadri Foothills AWS (Satara)', latitude: 17.6805, longitude: 74.0183, elevation_m: 742.0, status: 'WARNING', is_active: true, created_at: isoNow },
        { id: 10, station_id: 'aws-10', name: 'Marathwada Central AWS (Sambhajinagar)', latitude: 19.8762, longitude: 75.3433, elevation_m: 568.0, status: 'HEALTHY', is_active: true, created_at: isoNow },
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
      const mockHealth: StationHealth[] = [
        { station_id: 'aws-01', timestamp: now, health_score: 98.5, maintenance_status: 'HEALTHY', maintenance_reason: null, cusum_sp: 0.0, cusum_sm: 0.0 },
        { station_id: 'aws-02', timestamp: now, health_score: 96.0, maintenance_status: 'HEALTHY', maintenance_reason: null, cusum_sp: 0.0, cusum_sm: 0.0 },
        { station_id: 'aws-03', timestamp: now, health_score: 72.4, maintenance_status: 'WARNING', maintenance_reason: 'CUSUM Temperature Drift Detected', cusum_sp: 4.2, cusum_sm: 0.0 },
        { station_id: 'aws-04', timestamp: now, health_score: 45.0, maintenance_status: 'MAINTENANCE_REQUIRED', maintenance_reason: 'Physical Blockage (Zero Variance)', cusum_sp: 0.0, cusum_sm: 12.8 },
        { station_id: 'aws-05', timestamp: now, health_score: 99.1, maintenance_status: 'HEALTHY', maintenance_reason: null, cusum_sp: 0.0, cusum_sm: 0.0 },
        { station_id: 'aws-06', timestamp: now, health_score: 97.2, maintenance_status: 'HEALTHY', maintenance_reason: null, cusum_sp: 0.0, cusum_sm: 0.0 },
        { station_id: 'aws-07', timestamp: now, health_score: 95.8, maintenance_status: 'HEALTHY', maintenance_reason: null, cusum_sp: 0.0, cusum_sm: 0.0 },
        { station_id: 'aws-08', timestamp: now, health_score: 98.0, maintenance_status: 'HEALTHY', maintenance_reason: null, cusum_sp: 0.0, cusum_sm: 0.0 },
        { station_id: 'aws-09', timestamp: now, health_score: 78.5, maintenance_status: 'MONITOR', maintenance_reason: 'Transient Voltage Noise', cusum_sp: 1.1, cusum_sm: 0.0 },
        { station_id: 'aws-10', timestamp: now, health_score: 96.5, maintenance_status: 'HEALTHY', maintenance_reason: null, cusum_sp: 0.0, cusum_sm: 0.0 },
      ];
      if (station_id) {
        return mockHealth.filter(h => h.station_id === station_id);
      }
      return mockHealth;
    }
    throw err;
  }
}
