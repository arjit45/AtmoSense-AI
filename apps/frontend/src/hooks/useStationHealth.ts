import { useQuery } from '@tanstack/react-query';
import { fetchStations } from '../api/stations';

export function useStationHealth() {
  return useQuery({
    queryKey: ['stations'],
    queryFn: fetchStations,
  });
}
