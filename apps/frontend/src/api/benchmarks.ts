import { apiClient } from './client';
import { BenchmarkMetrics } from '../types/benchmark';

export async function runSyntheticBenchmark(num_samples: number = 50): Promise<BenchmarkMetrics> {
  const response = await apiClient.post<BenchmarkMetrics>('/benchmarks/run', null, {
    params: { num_samples },
  });
  return response.data;
}
