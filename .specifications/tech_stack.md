# AtmoSense AI — Finalized Tech Stack

Status: **Approved** (rev. 4 of planning). Source of truth: `PRD.txt` (AtmoSense AI, SIH26073).

---

## 1. Core stack

| Concern | Choice |
|---|---|
| Language / runtime | Python 3.12+ (central), TypeScript (dashboard); edge mirrored in Python fixed-point |
| Ingestion / API | **FastAPI + Uvicorn + Pydantic v2** — Layer 0 strict schema, malformed-packet rejection, health/readiness endpoints, WebSocket live feed, auto-OpenAPI, OAuth2/JWT + API-token auth |
| Real-time engine | **asyncio worker pool**; physics/temporal/spatial/behaviour concurrent via `asyncio.gather` (Section 25); CRITICAL-priority queue lanes preempt SUSPICIOUS (Section 27); queue backend abstracted (in-memory for demo, Redis swap-ready) |
| Storage | **PostgreSQL 16** (Docker). Section 39 tables: `raw_observation` (immutable/append-only), `qc_event`, `trusted_observation`, `sensor_health`, `station`, `model_version`, `users` |
| Stats / DSP | NumPy; custom rolling median/MAD/z-scores, rolling variance, freeze/stuck detection; **CUSUM** as the single primary drift/change-point detector (Sections 9–10) |
| Physics | Pure NumPy modules: Magnus/Tetens `es(T)`, vapor pressure, mixing ratio, conserved-moisture counterfactual (Sections 5–6), hard constraints gate (Section 7, Section 22) |
| Spatial | Custom **ordinary kriging** (NumPy/SciPy, cached variogram per neighbourhood (Section 19), elevation lapse-rate, hypsometric pressure normalization, trusted-neighbour weighting + evidence-quality/trust layer (Sections 11–12) |
| ML | scikit-learn **RandomForest vs LightGBM** benchmark (Section 16); **Ridge** for Tier-2 causal imputer (Section 20); `CalibratedClassifierCV` (Platt/isotonic) for confidence (Section 13); AUPRC/MCC/F1 given class imbalance |
| Explainability | Custom **leave-one-evidence-family-out counterfactual attribution** (Section 17) — deterministic, never called SHAP (Rule 4) |
| Healing | Tier-1 kriging → Tier-2 Ridge → Tier-3 climatological diurnal baseline → physics projection → constraint gate → accept or **DO_NOT_HEAL** (Sections 18–22); only VALID-status history fits models (Section 12); raw never overwritten |
| Health / maintenance | Health-score trajectory, risk signals, maintenance recommendations (Sections 23–24) |
| Energy | Adaptive escalation policy (NORMAL heartbeat / SUSPICIOUS / CRITICAL) + measured energy model vs fixed-rate baseline: packet bytes, cloud calls, CPU time (Section 26, Section 35) |
| Dashboard | **React + Vite + TypeScript + Tailwind**; Recharts + react-leaflet; WebSocket feed. Section 36 views: network health, live weather + map, anomaly feed, evidence panel, healing audit, sensor health, energy |
| Benchmarks / QA | pytest + pytest-asyncio + GitHub Actions (backend, ≥80% coverage on `pipeline/`); vitest + Testing Library (frontend, zero-failure gate); ruff + mypy + eslint; seeded synthetic fault injector (all Section 32 classes); per-stage P50/P95/P99 latency instrumentation; precision/recall/F1/AUPRC/MCC, EWPR, PHVR, healing MAE/RMSE, false alarms/1000; event-level metrics; Parquet datasets |
| Deploy | Docker Compose (postgres, api+workers, dashboard/nginx, benchmark runner); structured JSON logs; health/readiness endpoints; `model_version.json` + git SHA provenance; dashboard optionally on Vercel |

---

## 2. Testing & quality (first-class)

- **pytest + pytest-asyncio** unit tests per module: physics formulas vs hand-computed values, CUSUM on known drift/change-point series, kriging on synthetic fields, constraint-gate edge cases, DO_NOT_HEAL paths.
- **Golden-vector tests** proving the Python edge mirror is bit-exact to spec (Section 4 fixed-point arithmetic).
- **Integration tests**: observation → edge → pipeline → Postgres → API → dashboard contract.
- **Benchmark suite doubles as the validation protocol (Sections 31–35)**: seeded fault injector covering every Section 32 class, train/validation/frozen-test splits with time/station-aware separation, event-level + sample-level metrics, EWPR, PHVR, healing MAE/RMSE, false alarms/1000, per-stage latency (P50/P95/P99), energy vs fixed-rate baseline. Runs on a separate, **manually-triggered** `benchmark.yml` workflow (slow) — it does **not** block merges; run it before the final presentation, not on every push.
- **Gates** (block every push, per `ci.yml`): `lint` job — ruff + mypy + eslint; `backend-tests` — pytest, ≥80% coverage on `pipeline/`; `frontend-tests` — vitest/Testing Library, zero test failures; `integration-smoke` — full docker-compose stack.
