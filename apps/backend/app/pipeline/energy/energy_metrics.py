"""Energy consumption measurement and baseline comparison model."""
def compute_energy_savings(bytes_sent: int, baseline_bytes: int) -> float:
    if baseline_bytes <= 0:
        return 0.0
    return max(0.0, (1.0 - (bytes_sent / baseline_bytes)) * 100.0)
