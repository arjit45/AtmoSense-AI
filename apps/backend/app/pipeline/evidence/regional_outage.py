"""Regional outage signal detector."""


def compute_regional_outage_signal(
    offline_count: int, total_count: int, threshold: float = 0.4
) -> bool:
    if total_count == 0:
        return False
    return (offline_count / total_count) >= threshold
