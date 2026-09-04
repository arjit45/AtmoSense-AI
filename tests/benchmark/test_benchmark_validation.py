from benchmark.metrics import compute_benchmark_metrics
from benchmark.fault_injector import inject_fault

def test_fault_injection_and_metrics():
    obs = {"station_id": "AWS-101", "temperature_c": 20.0}
    corrupted = inject_fault(obs, "SPIKE")
    assert corrupted["temperature_c"] == 35.0

    metrics = compute_benchmark_metrics([1], [1])
    assert metrics["precision"] == 1.0
