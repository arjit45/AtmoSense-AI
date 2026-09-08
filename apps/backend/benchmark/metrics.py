"""Precision/Recall/F1/AUPRC/MCC/EWPR/PHVR/MAE/RMSE evaluation metrics."""
from typing import Dict, List

def compute_benchmark_metrics(y_true: List[str], y_pred: List[str]) -> Dict[str, float]:
    """
    Computes classification metrics for Fault vs Normal predictions.
    Assumes 'FAULT' or 'SUSPECT' represents a positive class (anomaly),
    and 'VALID' represents a negative class (normal).
    """
    tp = 0
    fp = 0
    tn = 0
    fn = 0

    # For EWPR (Extreme Weather Preservation Rate) we need to track if we falsely flagged normal data.
    # In a full harness, we'd pass metadata to identify extreme weather events specifically.
    # Here we'll treat EWPR as Specificity (True Negative Rate) for now as a proxy.
    
    for yt, yp in zip(y_true, y_pred):
        is_true_fault = yt in ["FAULT", "SUSPECT"]
        is_pred_fault = yp in ["FAULT", "SUSPECT"]

        if is_true_fault and is_pred_fault:
            tp += 1
        elif not is_true_fault and is_pred_fault:
            fp += 1
        elif is_true_fault and not is_pred_fault:
            fn += 1
        else:
            tn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    accuracy = (tp + tn) / (tp + tn + fp + fn) if (tp + tn + fp + fn) > 0 else 0.0
    
    # Extreme Weather Preservation Rate (proxy: TNR - how well we preserve valid data without false alarms)
    ewpr = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "accuracy": accuracy,
        "ewpr": ewpr,
        "false_alarms": fp,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn
    }
