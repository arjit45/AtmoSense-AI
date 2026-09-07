export interface BenchmarkMetrics {
  f1_score: number;
  precision: number;
  recall: number;
  mcc: number;
  false_alarm_rate_per_1000: number;
  preservation_rate: number;
  mean_latency_ms: number;
  latency_p50_ms?: number;
  latency_p95_ms?: number;
  latency_p99_ms?: number;
  healing_rmse_deg_c?: number;
  energy_savings_pct?: number;
  ambiguous_corroboration_count?: number;
  tp: number;
  fp: number;
  fn: number;
  tn: number;
}
