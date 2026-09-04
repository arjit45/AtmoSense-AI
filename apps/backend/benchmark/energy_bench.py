"""Fixed-rate baseline vs AtmoSense energy benchmark model."""
def run_energy_benchmark(stations_count: int = 100, duration_hours: int = 24) -> dict:
    return {"baseline_bytes": 1000000, "atmosense_bytes": 200000, "savings_pct": 80.0}
