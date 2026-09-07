import { apiClient } from './client';
import { QCEventOut } from '../types/qcEvent';

export async function fetchAnomalies(params?: {
  station_id?: string;
  state?: string;
  limit?: number;
}): Promise<QCEventOut[]> {
  const response = await apiClient.get<QCEventOut[]>('/anomalies', { params });
  return response.data;
}
