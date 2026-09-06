"""Persistence / freeze duration scoring based on consecutive repeated values."""

from typing import Optional, Sequence


def compute_persistence_score(
    history: Sequence[Optional[float]], current_val: Optional[float] = None
) -> float:
    """Computes a duration-weighted freeze score in [0.0, 1.0].
    Score = consecutive_repeats / window_size.
    Returns 1.0 for a fully stuck / frozen sensor stream.
    """
    if current_val is not None:
        full_stream = list(history) + [current_val]
    else:
        full_stream = list(history)

    clean_stream = [v for v in full_stream if v is not None]
    if len(clean_stream) < 2:
        return 0.0

    target = clean_stream[-1]
    consecutive_count = 0

    for val in reversed(clean_stream):
        if abs(val - target) < 1e-5:
            consecutive_count += 1
        else:
            break

    # 5 consecutive identical readings in high-precision sensors indicates stuck/frozen sensor
    return float(min(1.0, consecutive_count / 5.0))
