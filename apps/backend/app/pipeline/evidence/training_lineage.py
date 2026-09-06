"""Training lineage filter ensuring only VALID-status rows train ML models."""
from typing import Any, Dict, List


def filter_valid_lineage_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [r for r in rows if r.get("observation_state") == "VALID"]
