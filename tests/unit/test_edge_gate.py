"""Unit tests for the Python Layer-1 edge gate (evaluate_edge_gate).

Tests cover: normal pass-through, range violations, freeze detection,
MAD spike detection, and missingness escalation.
"""
import pytest
from app.pipeline.edge.edge_gate import evaluate_edge_gate


# ── Normal reading ─────────────────────────────────────────────────────

def test_edge_gate_normal():
    packet = {"temperature_c": 25.0, "pressure_hpa": 1013.25, "humidity_rh": 60.0}
    # Stable 6-reading history
    hist = [24.8, 24.9, 25.0, 25.1, 24.9, 25.0]
    assert evaluate_edge_gate(packet, hist) == "NORMAL"


# ── Range violations → CRITICAL ────────────────────────────────────────

def test_edge_gate_temp_above_range():
    packet = {"temperature_c": 70.0, "pressure_hpa": 1013.25, "humidity_rh": 60.0}
    assert evaluate_edge_gate(packet) == "CRITICAL"


def test_edge_gate_temp_below_range():
    packet = {"temperature_c": -90.0, "pressure_hpa": 1013.25, "humidity_rh": 60.0}
    assert evaluate_edge_gate(packet) == "CRITICAL"


def test_edge_gate_pressure_out_of_range():
    packet = {"temperature_c": 25.0, "pressure_hpa": 200.0, "humidity_rh": 60.0}
    assert evaluate_edge_gate(packet) == "CRITICAL"


def test_edge_gate_rh_above_100():
    packet = {"temperature_c": 25.0, "pressure_hpa": 1013.25, "humidity_rh": 110.0}
    assert evaluate_edge_gate(packet) == "CRITICAL"


# ── Sensor freeze detection → SUSPICIOUS ──────────────────────────────

def test_edge_gate_freeze():
    packet = {"temperature_c": 22.5, "pressure_hpa": 1013.25, "humidity_rh": 60.0}
    # 5 identical readings → freeze window
    hist = [22.5, 22.5, 22.5, 22.5, 22.5]
    result = evaluate_edge_gate(packet, hist)
    assert result == "SUSPICIOUS"


# ── MAD spike detection ────────────────────────────────────────────────

def test_edge_gate_spike_suspicious():
    """A 3°C deviation from a tight cluster should be flagged."""
    packet = {"temperature_c": 28.0, "pressure_hpa": 1013.25, "humidity_rh": 60.0}
    # Tight history; MAD ≈ 0.1, so 3°C dev ≫ 3 × MAD
    hist = [24.9, 25.0, 25.1, 24.9, 25.0, 25.1, 24.9, 25.0, 25.1, 25.0]
    result = evaluate_edge_gate(packet, hist)
    assert result in ("SUSPICIOUS", "CRITICAL")


def test_edge_gate_spike_critical():
    """A +15°C spike in a tight cluster must be CRITICAL."""
    packet = {"temperature_c": 40.0, "pressure_hpa": 1013.25, "humidity_rh": 60.0}
    hist = [24.9, 25.0, 25.1, 24.9, 25.0, 25.1, 24.9, 25.0, 25.1, 25.0]
    assert evaluate_edge_gate(packet, hist) == "CRITICAL"


# ── Missingness → SUSPICIOUS ──────────────────────────────────────────

def test_edge_gate_missing_value():
    packet = {"temperature_c": 25.0, "pressure_hpa": None, "humidity_rh": 60.0}
    result = evaluate_edge_gate(packet)
    assert result == "SUSPICIOUS"


# ── Short history (warmup) — no false positives ────────────────────────

def test_edge_gate_warmup_no_false_positive():
    """With fewer than 4 readings in history, spike/freeze must not trigger."""
    packet = {"temperature_c": 25.0, "pressure_hpa": 1013.25, "humidity_rh": 60.0}
    hist = [24.0]   # Only 1 reading — warmup
    assert evaluate_edge_gate(packet, hist) == "NORMAL"
