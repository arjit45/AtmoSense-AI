import { useQuery } from '@tanstack/react-query';
import { fetchEnergyMetrics } from '../api/energy';

export function useEnergyMetrics(stationId?: string) {
  return useQuery({
    queryKey: ['energyMetrics', stationId],
    queryFn: () => fetchEnergyMetrics(stationId),
    refetchInterval: 10000,
  });
}
