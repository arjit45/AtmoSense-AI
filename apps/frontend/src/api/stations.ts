import { apiClient } from './client';
import { StationOut, StationHealth } from '../types/station';

export async function fetchStations(): Promise<StationOut[]> {
  const response = await apiClient.get<StationOut[]>('/stations');
  return response.data;
}

export async function fetchStationHealth(station_id?: string): Promise<StationHealth[]> {
  const response = await apiClient.get<StationHealth[]>('/system/health', {
    params: station_id ? { station_id } : undefined,
  });
  return Array.isArray(response.data) ? response.data : [response.data];
}
