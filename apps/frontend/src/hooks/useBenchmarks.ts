import { useQuery } from '@tanstack/react-query';
import { fetchBenchmarkResults } from '../api/benchmarks';

export function useBenchmarks() {
  return useQuery({
    queryKey: ['benchmarks'],
    queryFn: fetchBenchmarkResults,
  });
}
