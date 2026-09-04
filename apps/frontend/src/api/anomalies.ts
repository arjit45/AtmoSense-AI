import { apiClient } from './client';
import { QCEventOut } from '../types/qcEvent';

export async function fetchAnomalies(): Promise<QCEventOut[]> {
  const response = await apiClient.get<QCEventOut[]>('/anomalies/');
  return response.data;
}
