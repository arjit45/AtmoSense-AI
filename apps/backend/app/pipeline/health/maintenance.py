"""Risk signals and predictive maintenance recommendation generator."""
def generate_maintenance_recommendation(health_score: float) -> str:
    if health_score < 40.0:
        return "URGENT: Replace sensor module"
    elif health_score < 70.0:
        return "SCHEDULE: Recalibrate sensor on next visit"
    return "HEALTHY: No maintenance required"
