import { apiClient } from './client';
import { TrustedObservationOut, HealingAuditOut } from '../types/observation';

export async function fetchTrustedObservations(station_id?: string, limit: number = 50): Promise<TrustedObservationOut[]> {
  const response = await apiClient.get<TrustedObservationOut[]>('/healing/trusted', {
    params: { station_id, limit },
  });
  return response.data;
}

export async function fetchHealingAudit(station_id?: string, limit: number = 50): Promise<HealingAuditOut[]> {
  const response = await apiClient.get<HealingAuditOut[]>('/healing/audit', {
    params: { station_id, limit },
  });
  return response.data;
}
