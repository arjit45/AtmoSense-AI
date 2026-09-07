# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary users are Operational Meteorologists, Weather Monitoring Analysts, System Administrators, Field Maintenance Engineers, and SIH Evaluators/Judges who require real-time telemetry quality control, explainable anomaly attribution, self-healing data streams, and low-power edge bandwidth optimization.

## Product Purpose

AtmoSense AI replaces traditional static threshold checks with a 7-stage intelligent quality control pipeline. It detects, classifies, explains, and self-heals corrupted Automatic Weather Station (AWS) observations in real time while preserving genuine extreme weather events (cold fronts, microbursts).

## Positioning

Pure-rule deterministic binary preservation boundary (100% extreme weather preservation, 0.00 False Alarms / 1,000) combined with Leave-One-Out (LOO) evidence layer score drop attribution fractions and machine learning failure-mode classification (`SPIKE`, `FREEZE`, `DRIFT`, `NOISE`, `STEP_SHIFT`, `NORMAL`).

## Operating Context

Long 8–12 hour monitoring shifts in control rooms or field tablets under varying ambient lighting. Requires fast visual scannability, clear Green/Amber/Red/Blue/Purple status badges, clean typography, interactive map tiles, and deep-dive evidence inspector panels without causing eye strain.

## Capabilities and Constraints

- React 18 + Vite 5 + TypeScript 5 + TailwindCSS 3.4 + Recharts 3.10 + React-Leaflet 4.2.
- 8 Core Views: Network Health, Live Weather Map, Anomaly Stream, Evidence Detail (XAI), Self-Healing Audit, Sensor Health & RUL, Energy & Edge Dashboard, Benchmark Results.
- Real-time WebSocket updates (`ws://localhost:8000/ws/live`) with Zustand state & React Query caching.

## Brand Commitments

- Name: AtmoSense AI (Intelligent Real-Time Anomaly Detection & Self-Healing System).
- Design Language: Soft Slate Night Mode & Clean Enterprise Light Mode (Dual Theme). High-contrast accessible badges, soft card borders, zero pitch-black glare.

## Product Principles

1. Evidence-Centric UX: Show *What happened, Why suspicious, Real weather vs fault, LOO Evidence, and Healing confidence* on every anomaly.
2. Operator Comfort: High legibility with dual-theme support (Soft Slate Night Mode & Clean Enterprise Light Mode).
3. Zero-Delay Scannability: Instant status badges, color-coded health gauges, and responsive data tables.

## Accessibility & Inclusion

WCAG 2.1 AAA high-contrast color badges, clear typography contrast, visible focus rings, keyboard accessible modal drawers and filters.
