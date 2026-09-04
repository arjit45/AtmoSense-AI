import { apiClient } from './client';
import { ObservationOut } from '../types/observation';

export async function fetchObservations(): Promise<ObservationOut[]> {
  const response = await apiClient.get<ObservationOut[]>('/data/');
  return response.data;
}
