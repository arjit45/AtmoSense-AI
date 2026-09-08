import { apiClient } from './client';

export interface HealingAuditRow {
  id: number;
  raw_obs_id?: number;
  station_id: string;
  timestamp: string;
  t_trusted: number;
  p_trusted: number;
  rh_trusted: number;
  t_source: string;
  reconstruction_reason: string;
  confidence: number;
}

export async function fetchHealingAudit(station_id?: string, limit: number = 50): Promise<HealingAuditRow[]> {
  const response = await apiClient.get<HealingAuditRow[]>('/healing', {
    params: { station_id, limit },
  });
  return response.data;
}
