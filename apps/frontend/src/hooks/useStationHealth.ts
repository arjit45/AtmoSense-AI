import { useQuery } from '@tanstack/react-query';
import { fetchStations, fetchStationHealth } from '../api/stations';

export function useStations() {
  return useQuery({
    queryKey: ['stations'],
    queryFn: fetchStations,
    refetchInterval: 10000,
  });
}

export function useStationHealth(stationId?: string) {
  return useQuery({
    queryKey: ['stationHealth', stationId],
    queryFn: () => fetchStationHealth(stationId),
    refetchInterval: 5000,
  });
}
