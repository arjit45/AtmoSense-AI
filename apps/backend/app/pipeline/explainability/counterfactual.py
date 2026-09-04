"""Leave-one-evidence-family-out counterfactual attribution (never call SHAP)."""
def compute_counterfactual_attribution(evidence_families: dict) -> dict:
    attributions = {}
    total_weight = sum(evidence_families.values()) if evidence_families else 1.0
    for family, weight in evidence_families.items():
        attributions[family] = weight / total_weight
    return attributions
