# AtmoSense AI (SIH26073)

> AI/ML-Based Intelligent Anomaly Detection and Observation Trust Layer for Automatic Weather Stations (AWS)

## Architecture & Specifications

This repository implements the 10-layer observation trust and self-healing intelligence pipeline for Automatic Weather Stations (AWS), supporting:
1. Cheap edge quality control (ESP32 C++ firmware & Python fixed-point mirror)
2. Meteorological/thermodynamic consistency (Magnus/Tetens formulas & conserved-moisture counterfactuals)
3. Long-window robust z-score, CUSUM drift detection, persistence, cross-channel coherence
4. Terrain-aware spatial corroboration (hypsometric pressure, lapse-rate temperature correction, ordinary kriging)
5. Weather-vs-sensor-fault hypothesis competition
6. ML-assisted failure diagnosis (RandomForest / LightGBM)
7. Confidence-aware self-healing (Tier-1 Kriging, Tier-2 Ridge, Tier-3 Climatological Diurnal Baseline)
8. Continuous sensor-health monitoring & predictive maintenance
9. Energy-aware transmission policy
10. Deterministic counterfactual attribution & evidence-centric React dashboard

### Source of Truth Specifications
All specifications are maintained in `.specifications/`:
- `PRD.txt`: Product Requirements Document (PRD v2)
- `architecture.md`: Complete Architectural Specifications (v1.6)
- `coding_division.txt`: Coding Division & Pinned Library Manifest (v1.0)
- `tech_stack.md`: Core Stack & Testing/QA Strategy (rev. 4)

## Getting Started

### Local Development
```bash
# 1. Start PostgreSQL & API Stack
docker compose up -d

# 2. Run Backend unit & integration tests
pytest

# 3. Lint (exact same commands as CI's `lint` job — ruff + mypy strict)
.venv/Scripts/python.exe scripts/lint.py   # or `python scripts/lint.py` if your venv is active

# 4. Start Frontend Dashboard
cd frontend
npm install
npm run dev
```
