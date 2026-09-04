import { apiClient } from './client';

export async function fetchHealingAudit(): Promise<any[]> {
  const response = await apiClient.get<any[]>('/healing/');
  return response.data;
}
