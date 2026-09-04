"""Trusted predictor mask blocking suspect channels from healing inputs."""
def apply_trusted_predictor_mask(channels: dict, suspect_channels: set) -> dict:
    return {k: v for k, v in channels.items() if k not in suspect_channels}
