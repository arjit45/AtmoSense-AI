import { useMutation } from '@tanstack/react-query';
import { runSyntheticBenchmark } from '../api/benchmarks';

export function useRunBenchmark() {
  return useMutation({
    mutationFn: (numSamples: number = 50) => runSyntheticBenchmark(numSamples),
  });
}
