import { useQuery } from '@tanstack/react-query';
import { fetchObservations } from '../api/observations';

export function useObservations() {
  return useQuery({
    queryKey: ['observations'],
    queryFn: fetchObservations,
  });
}
