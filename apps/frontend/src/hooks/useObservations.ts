import { useQuery } from '@tanstack/react-query';
import { fetchAnomalies } from '../api/anomalies';
import { fetchRawObservations } from '../api/observations';

export function useAnomalies(stationId?: string, stateFilter?: string, limit: number = 50) {
  return useQuery({
    queryKey: ['anomalies', stationId, stateFilter, limit],
    queryFn: () => fetchAnomalies({ station_id: stationId, state: stateFilter, limit }),
    refetchInterval: 5000,
  });
}

export function useRawObservations(stationId?: string, limit: number = 50) {
  return useQuery({
    queryKey: ['rawObservations', stationId, limit],
    queryFn: () => fetchRawObservations(stationId, limit),
    refetchInterval: 5000,
  });
}
