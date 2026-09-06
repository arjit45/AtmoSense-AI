"""Trusted predictor mask blocking suspect channels from healing inputs."""
from typing import Any, Dict, Set


def apply_trusted_predictor_mask(
    channels: Dict[str, Any], suspect_channels: Set[str]
) -> Dict[str, Any]:
    return {k: v for k, v in channels.items() if k not in suspect_channels}
