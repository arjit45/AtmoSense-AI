import { apiClient } from './client';
import { StationOut } from '../types/station';

export async function fetchStations(): Promise<StationOut[]> {
  const response = await apiClient.get<StationOut[]>('/stations/');
  return response.data;
}
