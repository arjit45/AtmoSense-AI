"""Training lineage filter ensuring only VALID-status rows train ML models."""
def filter_valid_lineage_rows(rows: list) -> list:
    return [r for r in rows if r.get("observation_state") == "VALID"]
