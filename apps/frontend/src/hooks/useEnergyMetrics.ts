import { useQuery } from '@tanstack/react-query';
import { fetchEnergyMetrics } from '../api/energy';

export function useEnergyMetrics() {
  return useQuery({
    queryKey: ['energy'],
    queryFn: fetchEnergyMetrics,
  });
}
