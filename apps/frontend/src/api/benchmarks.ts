import { apiClient } from './client';
import { BenchmarkResult } from '../types/benchmark';

export async function fetchBenchmarkResults(): Promise<BenchmarkResult[]> {
  const response = await apiClient.get<BenchmarkResult[]>('/benchmarks/');
  return response.data;
}

export async function triggerBenchmark(): Promise<{ status: string }> {
  const response = await apiClient.post<{ status: string }>('/benchmarks/trigger');
  return response.data;
}
