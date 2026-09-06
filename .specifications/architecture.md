====================================================================
AtmoSense AI — COMPLETE SYSTEM ARCHITECTURE
SIH26073 | v1.9 | Source of truth: PRD v2 + Tech Stack rev.4
====================================================================

Change log — this living document deliberately diverges from the
frozen v1.0 base that preceded it (superseded; not shipped in this folder).

NOTATION: references to the PRD are spelled out as "PRD Section N" (e.g.
"PRD Section 18" = PRD's Layer 8 self-healing section). This document's
own parts are always written out as "SECTION N" (e.g. "SECTION 7") and are
never abbreviated, so the two numbering schemes cannot collide.

  v1.9 — 3-Reading Freeze Rule, Colluding Fault Ambiguity Discrimination & 8-Scenario Pass:
    - 3-Reading Freeze Rule: Refined freeze persistence decision threshold from persistence > 0.8
      (5 consecutive readings / 25 min) to persistence >= 0.60 (3 consecutive readings / 15 min),
      reducing freeze false negatives and bringing benchmark F1 Score to 0.9333 [PASS] with zero
      false alarms (0.00 FA/1,000) and 100% extreme weather preservation.
    - Ambiguous Corroboration Discrimination: Added corroboration_ambiguous flag and confidence
      cap (<= 0.60) on HypothesisDecision when spatial peer agreement is high but cross-channel
      thermodynamic coherence indicates uncoupled single-channel step shifts (Scenario 8).
    - Pipeline Result & API Propagation: Forwarded corroboration_ambiguous flag from HypothesisDecision
      through PipelineResult into /api/v1/anomalies endpoint responses and evaluator tracking.
    - 8 Demo Scenarios: Added Scenario 8 (Colluding Single-Channel Fault) to demo_scenarios.py
      (8/8 demo scenarios passing cleanly in zero-network in-memory mode).
    - Use Cases & Docs Sync: Documented Use Case 8 and the Rule-Governed Boundary vs Diagnostic ML
      architecture across all 3 use_cases.md locations.

  v1.8 — Scenario Alignment, Generator Completion & Honest Metric Reporting Pass:
    - Scenario Alignment: Updated demo_scenarios.py to seed storm-front peer observations
      in Scenario 1 (with cosmetic print guard for overridden fingerprints), isolated RNG
      RH/pressure jitter in Scenario 3, and pre-seeded microburst peer observations in Scenario 7
      (7/7 demo scenarios passing).
    - Generator Completion: Added STEP_SHIFT fault class to synthetic dataset generator.
    - Classifier Retraining: Retrained failure mode classifier on updated 6-class dataset
      distribution and refreshed model_version.json provenance record.
    - Honest Metric Reporting: Added isolated Gaussian spatial jitter to neighbour seeds in
      evaluator.py for non-circular Healing RMSE (~0.2–0.4 °C), and updated scalability.py
      to measure 3 distinct metrics: Ingestion/Dispatch Throughput (≈6,600 msg/s), Queue Pop Speed
      (≈1,000,000 msg/s), and real single-worker End-to-End QC Drain Rate (≈15–30 msg/s).
    - Use Cases Deliverable: Exposed canonical use_cases.md at repo root and docs/ with
      honest throughput framing and corrected thresholds.

  v1.7 — SQLite DB Immutability, Load-Shedding & Portability Pass:
    - Immutability: Added DDL triggers (raw_observation_no_update, raw_observation_no_delete)
      enforcing append-only DB contract on SQLite (via Alembic migration a8f91b2c3d4e).
    - Queue Load-Shedding: QCDispatcher upgraded with non-blocking put_nowait()
      to shed load under traffic spikes, tracking dropped and enqueued packet counters
      exposed on /api/v1/system/health.
    - Change-Point Detection: Integrated step-shift detector into Layer 3 Temporal QC
      with K=1.5 threshold and full-window standard deviation scaling.
    - LOO Counterfactual Attribution: Replaced static weight normalization with genuine
      Leave-One-Out evidence layer score drop attribution fractions.
    - Architectural Portability: Documented dual-engine database strategy — file-backed/in-memory
      SQLite for zero-network CI/benchmarks/demos, postgresql+asyncpg (Supabase) for production.

  v1.6 — Plain-text typography pass:
    - Every section-sign glyph replaced with written-out references
      ("PRD Section N", "Section N", "Sections N-M") in this document,
      PRD.txt and tech_stack.md, so the shorthand no longer appears
      anywhere and no rendering depends on the glyph.

  v1.5 — File-name normalization pass:
    - Cross-document references normalized to the current file names
      (PRD.txt, architecture.md, coding_division.txt) wherever prose
      or headers cited pre-rename names.
    - Removed the surviving mention of the superseded v1.0 base filename.

  v1.4 — Enum & edge-state alignment pass:
    - PRD Section 40 pseudoflow fixed: state = VALID (extreme events preserved)
      instead of the undefined pseudo-state it previously wrote — the PRD's own Section 1 and Section 39
      enums never held that value. This doc's v1.1 enum decision is now
      mirrored in the PRD, so both documents agree everywhere.
    - EdgeState MISSING clarified here (Section 7) and in PRD Section 4: MISSING
      is a device-internal cycle outcome, never stored in
      raw_observation.edge_state (escalation-only); absence rides the
      per-channel availability axis.
    - Availability-axis citations corrected from "PRD Section 2" to "PRD Section 1"
      (the channel-aware status model lives in PRD Section 1, not Section 2).

  v1.3 — Consistency-audit pass:
    - Raw-retention policy (option a) is no longer just an "audited PRD
      fix" grafted in here — it is now formalized in PRD Section 3 RETENTION
      POLICY, so this document and the PRD agree on it explicitly.
    - RBAC moved from PRD's Phase-2 security list to Phase-1 in PRD Section 29,
      matching what SECTION 6 here already implements — no more
      Phase-1/Phase-2 disagreement on scope.
    - Schema gap fixed: raw_observation gains t/p/rh_availability columns
      (PRD Section 1 availability axis, COMPLETE/PARTIAL/MISSING/OFFLINE),
      separated out from edge_state (escalation level only); trusted_
      observation's t/p/rh_source enum gains IMPUTED, so RISK S4's CI
      assertion ("never touches RECONSTRUCTED/IMPUTED rows") now refers
      to a value the schema can actually hold.
    - StatusBadge references (3 places) corrected from a 4-state subset
      to all 6 canonical observation_state values.
    - Section 4's raw_observation comment pointer corrected to "Section 7"
      (its own part), removing an ambiguous self-reference.

  v1.2 — Cross-reference pass:
    - Section pointers corrected to coding_division.txt
      (tests/ → Section 3 Testing; pinned manifest → Section 4) after
      that doc renumbered PART 1–3 to SECTION 1–3.
    - recharts 3.x constraints note added to the charts/ tree so
      TimeSeriesChart and EnergyChart are built v3-native.

  v1.1 — Merge:
    - The v1.0 architecture document was kept verbatim as the base.
    - Audited PRD fixes grafted in: raw-retention policy (option a:
      edge-authoritative raw + heartbeat + periodic VALID-only sync),
      PRD Section 18 healing contract, PRD Section 11 spatial rules (time-aligned
      neighbours; RH never lapse-rate corrected), per-channel
      healing, VALID state-enum fix.


====================================================================
SECTION 0 — UNIFIED FULL-SYSTEM FLOW
====================================================================

This section shows the entire AtmoSense AI system as one connected
flow. Every component — hardware, edge firmware, backend pipeline,
database, workers, and React dashboard — appears in the sequence
in which data actually moves through the system.

Read this section first. Sections 1–9 then zoom into each layer.

──────────────────────────────────────────────────────────────────
TIER 0 — PHYSICAL HARDWARE  (on-site at AWS station)
──────────────────────────────────────────────────────────────────

  ┌─────────────────────────────────────────────────────────────┐
  │  AWS STATION                                                │
  │                                                             │
  │  [Temperature sensor]  ──┐                                 │
  │  [Pressure sensor]     ──┼──► Raw T / P / RH readings      │
  │  [Humidity sensor]     ──┘    (every sampling_interval s)  │
  └────────────────────────────────────────────────────────────-┘
                │
                │ analog/digital sensor read
                ▼

──────────────────────────────────────────────────────────────────
TIER 1 — ESP32 EDGE FIRMWARE  (C++, on-device)
──────────────────────────────────────────────────────────────────

  ┌─────────────────────────────────────────────────────────────┐
  │  ESP32 EDGE GATE                                            │
  │                                                             │
  │  fixed_point_qc.cpp                                         │
  │  ├── A: Hard range check  (impossible values → reject)      │
  │  ├── B: Missingness check (packet loss / null values)       │
  │  ├── C: Rate-of-change    (delta_x / delta_t)               │
  │  ├── D: Rolling median    (residual r_t)                    │
  │  ├── E: Robust z-score    (MAD-based, fixed-point)          │
  │  ├── F: Rolling variance  (freeze proximity indicator)      │
  │  └── G: Freeze/stuck      (near-zero variance + repeats)    │
  │                                                             │
  │  escalation.cpp                                             │
  │  ├── NORMAL   → heartbeat payload  (minimal bytes)          │
  │  ├── SUSPICIOUS → full observation + context window         │
  │  └── CRITICAL  → high-res context + priority flag           │
  │                                                             │
  │  api_client.cpp                                             │
  │  ├── HTTPS POST /api/v1/observations  [ApiKey header]       │
  │  └── If unreachable:                                        │
  │        buffer locally → mark PENDING_VERIFICATION           │
  │        retry with exponential backoff                       │
  │        flush buffered backlog in timestamp order            │
  │        on reconnect before resuming live traffic            │
  └─────────────────────────────────────────────────────────────┘
                │
                │ HTTPS POST /api/v1/observations
                │ Authorization: ApiKey <device_token>
                │ Body: ObservationIn JSON
                ▼

──────────────────────────────────────────────────────────────────
TIER 2 — BACKEND INGESTION LAYER  (FastAPI + Pydantic v2)
──────────────────────────────────────────────────────────────────

  ┌─────────────────────────────────────────────────────────────┐
  │  app/api/v1/ingest.py                                       │
  │                                                             │
  │  1. auth/api_key.py                                         │
  │     bcrypt verify device token → extract station_id         │
  │     Invalid token → 401 + structured error log             │
  │                                                             │
  │  2. pipeline/ingestion/schema_validator.py                  │
  │     Pydantic v2 strict validation                           │
  │     Malformed packet → 422 + reject (never stored)          │
  │                                                             │
  │  3. pipeline/ingestion/raw_store.py                         │
  │     INSERT INTO raw_observation  ← APPEND ONLY              │
  │     DB trigger: BEFORE UPDATE/DELETE → RAISE EXCEPTION      │
  │     Raw record is now permanently immutable                 │
  │                                                             │
  │  4. app/workers/qc_dispatcher.py                            │
  │     Enqueue to asyncio.Queue:                               │
  │     CRITICAL  → priority lane (preempts SUSPICIOUS head)    │
  │     SUSPICIOUS → standard lane                              │
  │     NORMAL    → lightweight heartbeat log (skip central QC) │
  │                                                             │
  │  5. Return 202 Accepted → ESP32                             │
  │     (processing is async; ESP32 does not wait)              │
  └─────────────────────────────────────────────────────────────┘
                │
                │ asyncio.Queue (in-process, Redis-swap-ready)
                ▼

──────────────────────────────────────────────────────────────────
TIER 3 — QC WORKER POOL  (≥2 stateless async replicas)
──────────────────────────────────────────────────────────────────

  ┌─────────────────────────────────────────────────────────────┐
  │  app/workers/qc_worker.py                                   │
  │                                                             │
  │  Any worker can handle any station (station-independent)    │
  │  Worker calls: pipeline/orchestrator.process_observation()  │
  │                                                             │
  │  NORMAL observations handled at edge; workers only see      │
  │  SUSPICIOUS and CRITICAL.                                   │
  └─────────────────────────────────────────────────────────────┘
                │
                │ calls process_observation(obs)
                ▼

──────────────────────────────────────────────────────────────────
TIER 4 — PIPELINE CORE  (pipeline/ — pure stateless computation)
──────────────────────────────────────────────────────────────────

  ┌─────────────────────────────────────────────────────────────┐
  │  pipeline/orchestrator.py                                   │
  │                                                             │
  │  STEP 1 — Raw already immutably stored (Tier 2 ✓)           │
  │                                                             │
  │  STEP 2 — Concurrent evidence computation                   │
  │           asyncio.gather fires all 4 simultaneously:        │
  │                                                             │
  │  ┌──────────────────────────────────────────────────────┐   │
  │  │ pipeline/physics/                                    │   │
  │  │   thermodynamics.py     Magnus/Tetens es(T), e, q    │   │
  │  │   moisture_counterfactual.py  RH_expected            │   │
  │  │   hard_constraints.py   constraint violation check   │   │
  │  │                              → PhysicsEvidence       │   │
  │  │                                                      │   │
  │  │ pipeline/temporal/              (concurrent ↕)       │   │
  │  │   central_zscore.py     long-window robust z-score   │   │
  │  │   cusum.py              S+/S- drift/change-point     │   │
  │  │   persistence.py        freeze duration scoring      │   │
  │  │   cross_channel.py      T/P/RH coherence             │   │
  │  │                              → TemporalEvidence      │   │
  │  │                                                      │   │
  │  │ pipeline/spatial/               (concurrent ↕)       │   │
  │  │   elevation_correction.py  lapse-rate T, hypso P     │   │
  │  │   kriging.py            ordinary kriging solve       │   │
  │  │   variogram_cache.py    cached covariance structure  │   │
  │  │   neighbour_trust.py    station_trust_score filter   │   │
  │  │                              → SpatialEvidence       │   │
  │  │                                                      │   │
  │  │ pipeline/edge/                  (concurrent ↕)       │   │
  │  │   edge_gate.py          Python mirror of ESP32 gate  │   │
  │  │   freeze_detector.py    variance + repeat patterns   │   │
  │  │                              → BehaviourEvidence     │   │
  │  └──────────────────────────────────────────────────────┘   │
  │           │  all 4 complete  │                              │
  │           └──────┬───────────┘                              │
  │                  ▼                                           │
  │  STEP 3 — Evidence Quality & Trust Layer                    │
  │           pipeline/evidence/                                │
  │           evidence_quality.py   quality_p/t/s/d/h ∈ [0,1] │
  │           trusted_predictor_mask.py  block suspect channels │
  │           regional_outage.py    outage fraction → signal    │
  │           training_lineage.py   VALID-only history filter   │
  │                                                             │
  │  STEP 4 — Hypothesis Engine                                 │
  │           pipeline/hypothesis/                              │
  │           scoring.py      W = Σ w_i·evidence_i (weather)   │
  │                           F = Σ v_i·evidence_i (fault)     │
  │           calibration.py  Platt/isotonic → confidence       │
  │           regional_outage_signal → bias toward PRESERVE     │
  │                                                             │
  │           Decision:                                         │
  │           ┌──────────┬──────────────┬───────────────┐       │
  │           │ PRESERVE │   DIAGNOSE   │   UNRESOLVED  │       │
  │           └────┬─────┴──────┬───────┴───────┬───────┘       │
  │                │            │               │               │
  │  STEP 5 — Counterfactual Attribution (all 3 branches)       │
  │           pipeline/explainability/counterfactual.py         │
  │           Leave-one-family-out (NOT SHAP)                   │
  │           → attribution vector stored in qc_event           │
  │                │            │               │               │
  │         trusted=raw    ┌────▼────┐    trusted=raw           │
  │         state=VALID    │DIAGNOSE │    state=UNRESOLVED       │
  │                        └────┬────┘                          │
  │                             │                               │
  │  STEP 6 — Fault Fingerprint + ML Classifier                 │
  │           fingerprints.py   spike/freeze/drift/noise match  │
  │           ml_classifier.py  RF/LightGBM failure-mode label  │
  │                             │                               │
  │  STEP 7 — Confidence Gate (5 conditions)                    │
  │           confidence_gate.py                                │
  │           ┌──── ALL PASS ────┐  ┌──── ANY FAIL ────┐        │
  │           │                 │  │                  │         │
  │           ▼                 │  ▼                  │         │
  │   HEALING CASCADE           │  DO_NOT_HEAL         │        │
  │   tier1_kriging.py          │  trusted = raw        │        │
  │   (cached variogram)        │  state = DO_NOT_HEAL  │        │
  │        │ unavailable        └───────────────────────┘        │
  │        ▼                                                     │
  │   tier2_ridge.py  (VALID history only)                      │
  │        │ unavailable                                         │
  │        ▼                                                     │
  │   tier3_climatology.py  (VALID history only)                │
  │        │                                                     │
  │        ▼                                                     │
  │   physics_projection.py  ← constraint gate                  │
  │   ┌──── PASSES ─────┐    ┌───── FAILS ─────┐                │
  │   │ state=RECONSTRUCTED  │ state=DO_NOT_HEAL│               │
  │   │ trusted=healed_val   │ trusted=raw      │               │
  │   └─────────────────┘    └─────────────────-┘               │
  │                                                             │
  │  STEP 8 — Sensor Health Update                              │
  │           health/health_score.py  → 0–100 trajectory        │
  │           health/maintenance.py   → maintenance ticket?      │
  └─────────────────────────────────────────────────────────────┘
                │
                │ structured result object
                ▼

──────────────────────────────────────────────────────────────────
TIER 5 — DATABASE WRITES  (PostgreSQL 16 via asyncpg)
──────────────────────────────────────────────────────────────────

  ┌─────────────────────────────────────────────────────────────┐
  │  Three concurrent async writes per processed observation:   │
  │                                                             │
  │  INSERT  qc_event          ← full evidence chain            │
  │           anomaly_score, severity, observation_state        │
  │           weather_score, fault_score, confidence            │
  │           physics_evidence (JSONB)                          │
  │           temporal_evidence (JSONB)                         │
  │           spatial_evidence (JSONB)                          │
  │           behaviour_evidence (JSONB)                        │
  │           attribution (JSONB — counterfactual scores)       │
  │           ml_label, ml_confidence, model_version_id         │
  │                                                             │
  │  INSERT  trusted_observation                                │
  │           T_trusted, P_trusted, RH_trusted                  │
  │           source (RAW/KRIGING/RIDGE/CLIMATOLOGY)            │
  │           uncertainty, physics_validated, confidence        │
  │                                                             │
  │  UPSERT  sensor_health                                      │
  │           health_score, cusum_sp, cusum_sm                  │
  │           anomaly_burden, maintenance_status                │
  └─────────────────────────────────────────────────────────────┘
                │
                │ asyncio task (non-blocking, after DB writes)
                ▼

──────────────────────────────────────────────────────────────────
TIER 6 — WEBSOCKET BROADCAST  (live push to dashboard)
──────────────────────────────────────────────────────────────────

  ┌─────────────────────────────────────────────────────────────┐
  │  app/api/ws/live_feed.py                                    │
  │                                                             │
  │  Broadcast QCEventOut to all authenticated WS subscribers   │
  │  Message: {"type": "qc_event", "data": QCEventOut}          │
  │  Clients can filter by station_ids subscription             │
  │  Heartbeat ping/pong every 30 s                             │
  └─────────────────────────────────────────────────────────────┘
                │
                │ wss:// WebSocket frames
                ▼

──────────────────────────────────────────────────────────────────
TIER 7 — BACKGROUND TASKS  (parallel loops, independent of above)
──────────────────────────────────────────────────────────────────

  ┌─────────────────────────────────────────────────────────────┐
  │  These run continuously alongside the ingestion path:       │
  │                                                             │
  │  variogram_cache.py   every 60 min                          │
  │    Refresh covariance structure per station-neighbourhood   │
  │    Early invalidate if trusted-neighbour set changes        │
  │    Result written to in-memory cache used by kriging.py     │
  │                                                             │
  │  outage_monitor.py    every 30 s                            │
  │    Count OFFLINE/PARTIAL fraction per region, rolling window│
  │    Update regional_outage_signal → read by hypothesis engine│
  │                                                             │
  │  health_updater.py    every 5 min                           │
  │    Recalculate sensor_health for all active stations        │
  │    Fire maintenance alerts if thresholds crossed            │
  └─────────────────────────────────────────────────────────────┘

──────────────────────────────────────────────────────────────────
TIER 8 — REACT DASHBOARD  (frontend — TypeScript + Vite)
──────────────────────────────────────────────────────────────────

  ┌─────────────────────────────────────────────────────────────┐
  │  Browser loads index.html + JS bundle (Vite/nginx)          │
  │                                                             │
  │  TWO CONCURRENT DATA CHANNELS:                              │
  │                                                             │
  │  ① WebSocket (live, push)                                   │
  │     hooks/useWebSocket.ts                                   │
  │     wss://api/ws/live?token=<JWT>                           │
  │     Incoming QCEventOut → liveStore (Zustand)               │
  │     liveStore throttles 500ms batches → triggers render     │
  │     Auto-reconnect with exponential backoff                 │
  │     ↓ feeds                                                 │
  │     AnomalyFeed.tsx      (live anomaly cards, virtualised)  │
  │     NetworkHealth.tsx    (fleet summary counts)             │
  │                                                             │
  │  ② REST polling (React Query, stale-while-revalidate)       │
  │     /api/v1/stations/network/summary    every 10 s          │
  │     /api/v1/stations/:id/health/latest  every 30 s          │
  │     /api/v1/energy/metrics              every 60 s          │
  │     ↓ feeds                                                 │
  │     LiveWeather.tsx      (T/P/RH + react-leaflet map)       │
  │     SensorHealth.tsx     (health trajectory per station)    │
  │     EnergyDashboard.tsx  (energy saving vs baseline)        │
  │                                                             │
  │  ON ANOMALY CLICK (user-driven REST fetch):                 │
  │     GET /api/v1/anomalies/:id          → full QCEventOut    │
  │     GET /api/v1/observations/raw/:id   → RawObservationOut  │
  │     GET /api/v1/healing/:obs_id        → HealingAuditOut    │
  │     ↓ feeds                                                 │
  │     EvidenceDetail.tsx                                      │
  │       HypothesisScore   (W vs F score visual)               │
  │       EvidenceBar ×4    (physics/temporal/spatial/behaviour)│
  │       TimeSeriesChart   (raw + trusted + anomaly markers)   │
  │       HealingRow        (raw/trusted/delta/method/conf)     │
  │       StatusBadge       (all 6: VALID/SUSPECT/FAULT/       │
  │                          RECONSTRUCTED/UNRESOLVED/DNH)      │
  │                                                             │
  │  AUTH FLOW:                                                 │
  │     POST /auth/login → access_token (memory) + refresh      │
  │       token (httpOnly cookie)                               │
  │     Axios interceptor: 401 → POST /auth/refresh → retry     │
  │     WS token: passed as ?token= query param (TLS enforced)  │
  └─────────────────────────────────────────────────────────────┘

──────────────────────────────────────────────────────────────────
COMPLETE SYSTEM: ONE-LINE SEQUENCE
──────────────────────────────────────────────────────────────────

  SENSOR READS T/P/RH
    → ESP32 fixed-point QC → EdgeState (NORMAL/SUSPICIOUS/CRITICAL)
    → HTTPS POST /api/v1/observations [ApiKey auth]  (NORMAL → minimal heartbeat bytes only; escalated → full packet)
    → Pydantic validate → INSERT raw_observation (immutable)
    → asyncio.Queue → QC worker pool (≥2 replicas)
    → asyncio.gather [ physics | temporal | spatial | behaviour ]
    → Evidence Quality Layer + Regional Outage Signal
    → Hypothesis Engine (W vs F) → PRESERVE / DIAGNOSE / UNRESOLVED
    → Counterfactual Attribution
    → [If DIAGNOSE] Confidence Gate → Healing Cascade → Physics Gate
    → INSERT qc_event + trusted_observation + UPSERT sensor_health
    → WebSocket broadcast → React liveStore → AnomalyFeed re-render
    → [On click] REST fetch → EvidenceDetail panel renders full chain

  BACKGROUND (always running in parallel):
    variogram_cache (60 min) | outage_monitor (30 s) | health_updater (5 min)

──────────────────────────────────────────────────────────────────
SYSTEM BOUNDARY DIAGRAM
──────────────────────────────────────────────────────────────────

  ╔═══════════════════════════════════════════════════════════════╗
  ║  FIELD                    │  CLOUD / SERVER                   ║
  ║                           │                                   ║
  ║  ┌────────────┐           │  ┌─────────────────────────────┐  ║
  ║  │ AWS Station│           │  │  FastAPI + Workers           │  ║
  ║  │  T/P/RH    │  HTTPS    │  │  (Python 3.12, Uvicorn)     │  ║
  ║  │  sensors   │──────────►│  │                             │  ║
  ║  │            │  ApiKey   │  │  pipeline/ (QC intelligence)│  ║
  ║  │  [ESP32]   │◄──────────│  │                             │  ║
  ║  │  edge QC   │  202 ACK  │  └──────────┬──────────────────┘  ║
  ║  └────────────┘           │             │ asyncpg             ║
  ║                           │             ▼                     ║
  ║                           │  ┌─────────────────────────────┐  ║
  ║                           │  │  PostgreSQL 16               │  ║
  ║                           │  │  raw_observation (immutable) │  ║
  ║                           │  │  qc_event                    │  ║
  ║                           │  │  trusted_observation         │  ║
  ║                           │  │  sensor_health               │  ║
  ║                           │  └──────────┬──────────────────-┘  ║
  ║                           │             │                      ║
  ║  ╔══════════════════╗     │  ┌──────────▼──────────────────┐  ║
  ║  ║  BROWSER         ║     │  │  REST API  +  WebSocket      │  ║
  ║  ║  React Dashboard ║◄────┼──│  /api/v1/*  /ws/live        │  ║
  ║  ║  (TypeScript)    ║ JWT │  │  JWT auth  ApiKey auth       │  ║
  ║  ║  7 evidence      ║────►│  └─────────────────────────────┘  ║
  ║  ║  panels          ║     │                                   ║
  ║  ╚══════════════════╝     │                                   ║
  ╚═══════════════════════════════════════════════════════════════╝

  Docker Compose wraps: postgres + api/workers + dashboard/nginx


====================================================================
SECTION 1 — PROJECT DIRECTORY STRUCTURE
====================================================================

atmosense/
│
├── backend/                          # Python 3.12 — FastAPI central server
│   │
│   ├── app/
│   │   ├── main.py                   # FastAPI application factory, lifespan, CORS, routers
│   │   ├── config.py                 # Settings (pydantic-settings); all thresholds/secrets
│   │   ├── dependencies.py           # Auth dependency injection (get_current_user, db session)
│   │   │
│   │   ├── api/                      # HTTP + WebSocket route handlers (thin controllers only)
│   │   │   ├── __init__.py
│   │   │   ├── router.py             # Central APIRouter aggregator
│   │   │   ├── v1/
│   │   │   │   ├── ingest.py         # POST /api/v1/observations  (edge → server)
│   │   │   │   ├── observations.py   # GET raw / trusted observation endpoints
│   │   │   │   ├── anomalies.py      # GET QC events, anomaly feed
│   │   │   │   ├── stations.py       # GET/PATCH station metadata, health
│   │   │   │   ├── healing.py        # GET healing audit records
│   │   │   │   ├── energy.py         # GET energy metrics
│   │   │   │   ├── benchmarks.py     # POST trigger benchmark; GET results
│   │   │   │   └── system.py         # GET /health  /readiness  /version
│   │   │   └── ws/
│   │   │       └── live_feed.py      # WebSocket /ws/live — pushes QC events to dashboard
│   │   │
│   │   ├── auth/                     # Authentication & authorisation
│   │   │   ├── __init__.py
│   │   │   ├── jwt_handler.py        # create_token, decode_token, refresh logic
│   │   │   ├── oauth2.py             # OAuth2PasswordBearer scheme
│   │   │   ├── api_key.py            # API-token validator (for ESP32 device auth)
│   │   │   └── rbac.py               # Role definitions: DEVICE / VIEWER / ANALYST / ADMIN
│   │   │
│   │   ├── models/                   # SQLAlchemy ORM models (one file per DB table)
│   │   │   ├── __init__.py
│   │   │   ├── raw_observation.py    # Table: raw_observation  (immutable/append-only)
│   │   │   ├── qc_event.py           # Table: qc_event
│   │   │   ├── trusted_observation.py# Table: trusted_observation
│   │   │   ├── sensor_health.py      # Table: sensor_health
│   │   │   ├── station.py            # Table: station (metadata registry)
│   │   │   ├── model_version.py      # Table: model_version (provenance)
│   │   │   └── user.py               # Table: user (auth)
│   │   │
│   │   ├── schemas/                  # Pydantic v2 request/response schemas
│   │   │   ├── __init__.py
│   │   │   ├── observation.py        # ObservationIn, ObservationOut, ChannelStatus
│   │   │   ├── qc_event.py           # QCEventOut, EvidenceChain, HypothesisScore
│   │   │   ├── trusted.py            # TrustedObservationOut
│   │   │   ├── station.py            # StationOut, StationHealth
│   │   │   ├── healing.py            # HealingAuditOut
│   │   │   ├── energy.py             # EnergyMetricsOut
│   │   │   └── auth.py               # TokenOut, LoginIn, ApiKeyOut
│   │   │
│   │   ├── db/                       # Database layer
│   │   │   ├── __init__.py
│   │   │   ├── engine.py             # Async SQLAlchemy engine + session factory
│   │   │   ├── migrations/           # Alembic migration scripts
│   │   │   │   ├── env.py
│   │   │   │   └── versions/
│   │   │   └── seed.py               # Dev/test data seeder
│   │   │
│   │   ├── workers/                  # Async background processing
│   │   │   ├── __init__.py
│   │   │   ├── qc_dispatcher.py      # asyncio.Queue dispatcher — routes NORMAL/SUSPICIOUS/CRITICAL
│   │   │   ├── qc_worker.py          # Worker pool — calls pipeline.process_observation()
│   │   │   ├── variogram_cache.py    # Periodic variogram refresh background task
│   │   │   ├── outage_monitor.py     # Regional outage fraction tracker (rolling window)
│   │   │   └── health_updater.py     # Periodic sensor_health recalculation
│   │   │
│   │   └── middleware/
│   │       ├── __init__.py
│   │       ├── logging.py            # Structured JSON request/response logging
│   │       ├── rate_limit.py         # Per-device and per-IP rate limiting
│   │       └── timing.py             # Per-endpoint latency instrumentation (P50/P95/P99)
│   │
│   ├── pipeline/                     # Core QC intelligence (stateless, independently testable)
│   │   ├── __init__.py
│   │   │
│   │   ├── ingestion/                # Layer 0 — schema validation + raw storage
│   │   │   ├── __init__.py
│   │   │   ├── schema_validator.py   # Pydantic-based packet validation
│   │   │   └── raw_store.py          # Async append-only DB write (no update/delete ever)
│   │   │
│   │   ├── edge/                     # Layer 1 — ESP32 mirror (Python fixed-point)
│   │   │   ├── __init__.py
│   │   │   ├── edge_gate.py          # Orchestrates all edge features → EdgeResult
│   │   │   ├── range_check.py        # Feature A: hard physical bounds
│   │   │   ├── missingness.py        # Feature B: missing/partial detection
│   │   │   ├── rate_of_change.py     # Feature C: delta_x / delta_t
│   │   │   ├── rolling_median.py     # Feature D: rolling median residual
│   │   │   ├── robust_zscore.py      # Feature E: MAD robust z-score
│   │   │   ├── rolling_variance.py   # Feature F: local variance
│   │   │   └── freeze_detector.py    # Feature G: stuck/freeze detection
│   │   │
│   │   ├── physics/                  # Layer 2 — Meteorological physics engine
│   │   │   ├── __init__.py
│   │   │   ├── thermodynamics.py     # Magnus/Tetens: es(T), e, q, dew point, density
│   │   │   ├── moisture_counterfactual.py # Conserved-moisture RH_expected
│   │   │   └── hard_constraints.py   # RH∈[0,100], e≤es(T), P>e, q≥0, operational bounds
│   │   │
│   │   ├── temporal/                 # Layer 3 — Temporal intelligence
│   │   │   ├── __init__.py
│   │   │   ├── temporal_qc.py        # Orchestrates temporal evidence → TemporalEvidence
│   │   │   ├── central_zscore.py     # Long-window robust z-score (complements edge, no dup)
│   │   │   ├── persistence.py        # Persistence / freeze-duration scoring
│   │   │   ├── cross_channel.py      # Cross-channel coherence check (T vs P vs RH)
│   │   │   └── cusum.py              # CUSUM S+/S- — primary drift/change-point detector
│   │   │
│   │   ├── spatial/                  # Layer 4 — Terrain-aware spatial corroboration
│   │   │   ├── __init__.py
│   │   │   ├── spatial_qc.py         # Orchestrates spatial evidence → SpatialEvidence
│   │   │   ├── elevation_correction.py # Temperature lapse-rate + hypsometric P normalisation
│   │   │   ├── kriging.py            # Ordinary kriging: variogram weights solve (uses cache)
│   │   │   ├── variogram_cache.py    # Per-neighbourhood covariance structure cache
│   │   │   └── neighbour_trust.py    # station_trust_score, trusted-neighbour filter
│   │   │
│   │   ├── evidence/                 # Layer 5 — Evidence quality & trust layer
│   │   │   ├── __init__.py
│   │   │   ├── evidence_quality.py   # quality_p/t/s/d/h scoring → EvidenceQualityVector
│   │   │   ├── trusted_predictor_mask.py # Blocks suspect channels from healing inputs
│   │   │   ├── regional_outage.py    # Correlated outage fraction tracker → outage_signal
│   │   │   └── training_lineage.py   # Filters VALID-only history for model fitting
│   │   │
│   │   ├── hypothesis/               # Layer 6 — Weather-vs-fault hypothesis engine
│   │   │   ├── __init__.py
│   │   │   ├── hypothesis_engine.py  # W/F score fusion → PRESERVE/DIAGNOSE/UNRESOLVED
│   │   │   ├── scoring.py            # Weighted evidence aggregation (W, F formulas)
│   │   │   ├── calibration.py        # Platt/isotonic confidence calibration
│   │   │   ├── fingerprints.py       # Fault fingerprint matching (spike/freeze/drift/noise)
│   │   │   └── ml_classifier.py      # RandomForest/LightGBM failure-mode classifier
│   │   │
│   │   ├── healing/                  # Layer 7 — Confidence-aware self-healing cascade
│   │   │   ├── __init__.py
│   │   │   ├── healing_orchestrator.py # Confidence gate → tier cascade → physics gate
│   │   │   ├── confidence_gate.py    # 5-condition gate → HEAL or DO_NOT_HEAL
│   │   │   ├── tier1_kriging.py      # Tier-1: terrain-aware kriging (uses variogram cache)
│   │   │   ├── tier2_ridge.py        # Tier-2: causal Ridge regression (VALID history only)
│   │   │   ├── tier3_climatology.py  # Tier-3: diurnal climatological baseline
│   │   │   └── physics_projection.py # Post-healing physics constraint gate
│   │   │
│   │   ├── health/                   # Layer 8 — Sensor health & predictive maintenance
│   │   │   ├── __init__.py
│   │   │   ├── health_score.py       # Continuous 0–100 trajectory score
│   │   │   └── maintenance.py        # Risk signals → maintenance recommendation
│   │   │
│   │   ├── explainability/           # Layer 9 — Counterfactual evidence attribution
│   │   │   ├── __init__.py
│   │   │   └── counterfactual.py     # Leave-one-family-out attribution (NOT SHAP)
│   │   │
│   │   ├── energy/                   # Layer 10 — Energy measurement & adaptive policy
│   │   │   ├── __init__.py
│   │   │   ├── escalation_policy.py  # NORMAL/SUSPICIOUS/CRITICAL transmission rules
│   │   │   └── energy_metrics.py     # E_obs measurement; energy saving vs baseline
│   │   │
│   │   └── orchestrator.py           # process_observation() — concurrent pipeline entry point
│   │
│   ├── benchmark/                    # Benchmark suite (isolated from production code)
│   │   ├── __init__.py
│   │   ├── fault_injector.py         # Seeded synthetic fault injection (all PRD Section 32 classes)
│   │   ├── metrics.py                # Precision/Recall/F1/AUPRC/MCC/EWPR/PHVR/MAE/RMSE
│   │   ├── latency.py                # P50/P95/P99 per-stage timing harness
│   │   ├── energy_bench.py           # Fixed-rate baseline vs AtmoSense energy model
│   │   ├── scalability.py            # 10/100/1000-station + burst-load simulation
│   │   └── runner.py                 # Orchestrates full benchmark run; writes Parquet results
│   │
│   ├── models/                       # Persisted ML artefacts (gitignored binaries)
│   │   ├── classifier_rf.pkl
│   │   ├── classifier_lgbm.pkl
│   │   ├── ridge_T.pkl
│   │   ├── ridge_P.pkl
│   │   ├── ridge_RH.pkl
│   │   └── model_version.json        # Git SHA, data filter, date-range, metric snapshot
│   │
│   ├── tests/                        # → see Coding Division Section 3 (Testing)
│   │
│   ├── Dockerfile
│   ├── requirements.txt              # Pinned library versions (Coding Division Section 4)
│   ├── alembic.ini
│   └── pyproject.toml                # ruff + mypy config
│
├── edge/                             # C++ ESP32 firmware
│   ├── src/
│   │   ├── main.cpp                  # Arduino/ESP-IDF entry point
│   │   ├── fixed_point_qc.cpp/.h     # All 7 edge features in fixed-point arithmetic
│   │   ├── ring_buffer.cpp/.h        # Circular buffer for rolling stats
│   │   ├── edge_gate.cpp/.h          # Orchestrates features → EdgeState enum
│   │   ├── escalation.cpp/.h         # Transmission decision + retry/backoff logic
│   │   └── api_client.cpp/.h         # HTTPS POST to ingestion endpoint + PENDING_VERIFICATION
│   ├── test/
│   │   └── test_edge_golden.cpp      # Unity golden-vector tests (bit-exact to Python mirror)
│   └── platformio.ini
│
├── frontend/                         # TypeScript + React + Vite dashboard
│   │
│   ├── src/
│   │   ├── main.tsx                  # App entry, React root
│   │   ├── App.tsx                   # Router, global providers
│   │   │
│   │   ├── pages/                    # Top-level route pages
│   │   │   ├── NetworkHealth.tsx     # Panel A: fleet status overview
│   │   │   ├── LiveWeather.tsx       # Panel B: live T/P/RH + station map
│   │   │   ├── AnomalyFeed.tsx       # Panel C: real-time anomaly stream
│   │   │   ├── EvidenceDetail.tsx    # Panel D: per-observation evidence panel
│   │   │   ├── HealingAudit.tsx      # Panel E: raw vs trusted healing audit
│   │   │   ├── SensorHealth.tsx      # Panel F: health trajectory per station
│   │   │   ├── EnergyDashboard.tsx   # Panel G: energy metrics + savings
│   │   │   └── BenchmarkResults.tsx  # Benchmark metrics viewer (8th page —
│   │   │       complements evidence panels A–G; not an evidence panel)
│   │   │
│   │   ├── components/               # Reusable UI components
│   │   │   ├── layout/
│   │   │   │   ├── Sidebar.tsx
│   │   │   │   ├── TopBar.tsx
│   │   │   │   └── Layout.tsx
│   │   │   ├── charts/
│   │   │   │   ├── TimeSeriesChart.tsx  # Recharts line: raw vs trusted
│   │   │   │   ├── EvidenceBar.tsx      # Physics/temporal/spatial/behaviour bars
│   │   │   │   ├── HealthGauge.tsx      # 0–100 health score gauge
│   │   │   │   ├── HypothesisScore.tsx  # Weather vs fault score visual
│   │   │   │   └── EnergyChart.tsx      # Energy saving vs baseline
│   │   │   │   # recharts 3.x constraints (pin 3.10.1): build v3-native — no 2.x idioms
│   │   │   │   #   • custom tooltip content: type = TooltipContentProps (label?: undefined|string|number)
│   │   │   │   #   • no <Cell>: per-bar/segment colour via shape/fill or series split
│   │   │   │   #   • gone: isFront, alwaysShow, CategoricalChartState, Bar activeIndex, Customized-internal-state
│   │   │   │   #   • dual-axis charts: axisId on axes + matching CartesianGrid xAxisId/yAxisId or grid fails
│   │   │   │   #   • Area connectNulls maps null → 0: filter gaps, never bridge them
│   │   │   │   #   • anomaly markers: ReferenceDot or useXAxisScale/useYAxisScale (v3.8+) — never state hacks
│   │   │   │   #   • a11y on by default; z-order = JSX render order; explicit Legend names
│   │   │   ├── map/
│   │   │   │   └── StationMap.tsx       # react-leaflet station markers + health colour
│   │   │   ├── anomaly/
│   │   │   │   ├── AnomalyCard.tsx      # Single anomaly event card
│   │   │   │   └── EvidencePanel.tsx    # Full evidence chain panel
│   │   │   ├── healing/
│   │   │   │   └── HealingRow.tsx       # Raw/trusted/diff/method/confidence row
│   │   │   └── shared/
│   │   │       ├── StatusBadge.tsx      # all 6 observation_state values: VALID/SUSPECT/
│   │   │       │                        # FAULT/RECONSTRUCTED/UNRESOLVED/DO_NOT_HEAL
│   │   │       ├── ConfidenceBar.tsx
│   │   │       └── Tooltip.tsx
│   │   │
│   │   ├── hooks/                    # Custom React hooks
│   │   │   ├── useWebSocket.ts       # WS connection manager, reconnect, message queue
│   │   │   ├── useObservations.ts    # React Query data fetching + cache
│   │   │   ├── useStationHealth.ts
│   │   │   ├── useEnergyMetrics.ts
│   │   │   └── useBenchmarks.ts   # Benchmark run list + results (React Query)
│   │   │
│   │   ├── store/                    # Zustand global state
│   │   │   ├── liveStore.ts          # Live WS event buffer (latest N per station)
│   │   │   ├── filterStore.ts        # Global filters: station, severity, time range
│   │   │   └── authStore.ts          # JWT token + user role
│   │   │
│   │   ├── api/                      # Typed API client (axios instances)
│   │   │   ├── client.ts             # Axios instance, interceptors, token refresh
│   │   │   ├── observations.ts
│   │   │   ├── anomalies.ts
│   │   │   ├── stations.ts
│   │   │   ├── healing.ts
│   │   │   ├── energy.ts
│   │   │   └── benchmarks.ts
│   │   │
│   │   ├── types/                    # Shared TypeScript types (mirrors backend schemas)
│   │   │   ├── observation.ts
│   │   │   ├── qcEvent.ts
│   │   │   ├── station.ts
│   │   │   ├── energy.ts
│   │   │   └── benchmark.ts
│   │   │
│   │   └── utils/
│   │       ├── formatters.ts         # Date, unit, precision formatters
│   │       └── stateColours.ts       # VALID→green, FAULT→red, DO_NOT_HEAL→orange etc.
│   │
│   ├── tests/                        # → see Coding Division Section 3 (Testing)
│   ├── index.html
│   ├── vite.config.ts
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   └── package.json                  # Pinned versions (Coding Division Section 4)
│
├── docker-compose.yml                # postgres + api + dashboard/nginx + benchmark runner
├── docker-compose.test.yml           # Isolated test DB + API for CI
├── .env.example
├── .github/
│   └── workflows/
│       ├── ci.yml                    # lint (ruff+mypy+eslint) + full test suite
│       └── benchmark.yml             # On-demand benchmark runner
└── README.md


====================================================================
SECTION 2 — FRONTEND FLOW
====================================================================

  Browser
    |
    | 1. Initial load → Vite/nginx serves index.html + JS bundle
    |
    v
  App.tsx
    |
    | 2. Auth check (authStore): JWT present and valid?
    |   ├─ No  → redirect to /login
    |   └─ Yes → render layout + route to requested page
    |
    v
  Layout.tsx  (Sidebar + TopBar + <Outlet />)
    |
    | 3. On mount: WS connection opened via useWebSocket()
    |   - Connects to wss://api/ws/live?token=<JWT>
    |   - Receives QCEventOut messages → stored in liveStore (Zustand)
    |   - Auto-reconnect with exponential backoff
    |
    | 4. Each page uses React Query (useObservations, etc.) for REST data
    |   - Stale-while-revalidate; polling intervals per data type:
    |       /network-health    → 10 s polling
    |       /anomalies         → live via WS (no poll)
    |       /sensor-health     → 30 s polling
    |       /energy            → 60 s polling
    |
    v
  Per-Page Flow (example: EvidenceDetail)
    |
    | 5. User clicks an anomaly card in AnomalyFeed
    |    → React Router navigates to /evidence/:qc_event_id
    |
    | 6. EvidenceDetail fetches:
    |    GET /api/v1/anomalies/:id         → QCEventOut (full evidence chain)
    |    GET /api/v1/observations/raw/:id  → RawObservationOut
    |    GET /api/v1/healing/:obs_id       → HealingAuditOut
    |
    | 7. Renders:
    |    HypothesisScore   (weather_score vs fault_score)
    |    EvidenceBar ×4    (physics / temporal / spatial / behaviour)
    |    TimeSeriesChart   (raw value + trusted value + anomaly markers)
    |    HealingRow        (raw / trusted / delta / method / confidence / physics_validated)
    |    StatusBadge       (observation state, all 6: VALID / SUSPECT / FAULT /
    |                       RECONSTRUCTED / UNRESOLVED / DO_NOT_HEAL)
    |
    v
  StationMap (LiveWeather page)
    |
    | 8. react-leaflet renders station markers
    |    Marker colour = derived from sensor_health.health_score
    |    Click → panel shows latest T/P/RH + evidence summary
    |
    v
  Auth Refresh Flow
    |
    | 9. Axios interceptor catches 401 → calls /auth/refresh with refresh token
    |    Success → update authStore → retry original request
    |    Failure → clear authStore → redirect /login


====================================================================
SECTION 3 — BACKEND FLOW
====================================================================

──────────────────────────────────────────────────────────────────
3A. INGESTION FLOW  (ESP32 → Server → DB)
──────────────────────────────────────────────────────────────────

ESP32 Edge Device
  |
  | POST /api/v1/observations
  |   Headers: Authorization: ApiKey <device_token>
  |   Body: ObservationIn JSON
  |
  v
FastAPI  [ingest.py]
  |
  | 1. auth/api_key.py: validate device API token → get station_id
  | 2. schema_validator.py: Pydantic v2 strict validation
  |    Reject malformed packets → 422 + structured error log
  | 3. raw_store.py: INSERT into raw_observation (append-only)
  |    Immutability enforced by DB-level trigger (no UPDATE/DELETE)
  | 4. Enqueue observation to qc_dispatcher (asyncio.Queue)
  |    CRITICAL observations → priority_queue (preempts SUSPICIOUS)
  | 5. Return 202 Accepted immediately (async processing)
  |
  v
qc_dispatcher.py  (background task)
  |
  | Routes by edge_state from observation:
  |   NORMAL     → lightweight record; skip central QC; heartbeat log
  |   SUSPICIOUS → QC worker (standard priority)
  |   CRITICAL   → QC worker (high priority, preempts queue head)
  |   PENDING_VERIFICATION → buffered on ESP32; processed in order
  |
  v
qc_worker.py  (asyncio worker pool — ≥2 replicas)
  |
  | Calls orchestrator.process_observation(obs)
  |
  v

──────────────────────────────────────────────────────────────────
3B. PIPELINE ORCHESTRATION  (orchestrator.py)
──────────────────────────────────────────────────────────────────

process_observation(obs):
  |
  | STEP 1 — Raw already stored (Layer 0 ✓)
  |
  | STEP 2 — Edge QC result (already included in obs from ESP32)
  |   If NORMAL → record heartbeat → return trusted_raw
  |
  | STEP 3 — Concurrent evidence computation (asyncio.gather)
  |   ┌──────────────────────────────────────────────────┐
  |   │  physics_qc(obs)      → PhysicsEvidence          │
  |   │  temporal_qc(obs)     → TemporalEvidence + CUSUM │
  |   │  spatial_qc(obs)      → SpatialEvidence          │
  |   │  sensor_behaviour(obs)→ BehaviourEvidence        │
  |   └──────────────────────────────────────────────────┘
  |   All 4 fire simultaneously; hypothesis engine awaits all 4.
  |   Spatial rules (PRD Section 11) — time-aligned neighbours only: only neighbours
  |     within the configured temporal alignment window contribute;
  |     stale/asynchronous observations are excluded or down-weighted
  |     (distant timestamps are never treated as simultaneous weather).
  |   RH (PRD Section 11): compared via local neighbour relationships +
  |     moisture-derived features + temporal consistency — never a
  |     universal altitude (lapse-rate) correction.
  |
  | STEP 4 — Evidence quality scoring
  |   evidence_quality.py computes quality_p, quality_t, quality_s, quality_d, quality_h
  |   regional_outage.py checks regional_outage_signal
  |   trusted_predictor_mask.py builds mask for healing
  |
  | STEP 5 — Hypothesis engine
  |   hypothesis_engine.py:
  |     W = weighted sum of weather evidence families
  |     F = weighted sum of fault evidence families
  |     Apply regional_outage_signal bias if active
  |   → Decision: PRESERVE | DIAGNOSE | UNRESOLVED
  |
  | STEP 6 — Counterfactual attribution
  |   counterfactual.py: leave-one-family-out
  |   → Attribution vector (NOT SHAP) stored in qc_event
  |
  | STEP 7 — Branch on hypothesis result:
  |
  |   ┌── PRESERVE ──────────────────────────────────────────┐
  |   │   state = VALID (extreme events preserved)           │
  |   │   trusted_value = raw_value                          │
  |   └──────────────────────────────────────────────────────┘
  |
  |   ┌── DIAGNOSE ──────────────────────────────────────────┐
  |   │   fingerprints.py: fault fingerprint match           │
  |   │   ml_classifier.py: RF/LightGBM failure mode label  │
  |   │   confidence_gate.py: 5-condition gate               │
  |   │   If gate PASSES — heal per faulted channel only:    │
  |   │     Tier-1 kriging   (cached variogram)              │
  |   │     → if unavailable: Tier-2 Ridge (VALID history)  │
  |   │     → if unavailable: Tier-3 climatology             │
  |   │     physics_projection.py: constraint validation     │
  |   │     If passes: state = RECONSTRUCTED                 │
  |   │     If fails:  state = DO_NOT_HEAL                   │
  |   │   If gate FAILS → state = DO_NOT_HEAL                │
  |   └──────────────────────────────────────────────────────┘
  |
  |   ┌── UNRESOLVED ────────────────────────────────────────┐
  |   │   state = UNRESOLVED                                 │
  |   │   trusted_value = raw_value                          │
  |   └──────────────────────────────────────────────────────┘
  |
  | STEP 8 — Sensor health update
  |   health_score.py: update trajectory (CUSUM + anomaly burden + etc.)
  |   maintenance.py: check risk signals → create ticket if threshold met
  |
  | STEP 9 — Persist results
  |   INSERT qc_event (full evidence chain + attribution)
  |   INSERT trusted_observation
  |   UPSERT sensor_health
  |
  | STEP 10 — Push to WebSocket
  |   Broadcast QCEventOut to all connected /ws/live subscribers
  |
  | STEP 11 — Energy accounting
  |   energy_metrics.py: record packet_bytes, cloud_calls, cpu_ns
  |   Compare vs fixed-rate baseline for this observation
  |   Baseline = fixed-rate full transmission of every sample;
  |     AtmoSense communication cost = heartbeats + escalated packets
  |     + periodic VALID-only sync bytes — NORMAL is never measured
  |     as full-rate transmission.
  |
  └── Return result

──────────────────────────────────────────────────────────────────
3C. BACKGROUND TASKS  (workers/)
──────────────────────────────────────────────────────────────────

variogram_cache.py     — runs every 60 min (configurable)
  Refreshes covariance structure per station-neighbourhood
  Invalidates early if trusted-neighbour set changes materially

outage_monitor.py      — runs every 30 s
  Counts OFFLINE/PARTIAL fraction per region in rolling window
  Updates regional_outage_signal in shared in-memory state

health_updater.py      — runs every 5 min
  Recalculates sensor_health records using latest CUSUM + anomaly burden
  Fires maintenance alerts if thresholds crossed


====================================================================
SECTION 4 — DATABASE STRUCTURE
====================================================================

Engine: PostgreSQL 16 (Docker)
ORM: SQLAlchemy 2.x async
Migrations: Alembic

──────────────────────────────────────────────────────────────────
TABLE: raw_observation          (IMMUTABLE — append-only by trigger)
──────────────────────────────────────────────────────────────────
id                  BIGSERIAL PRIMARY KEY
station_id          VARCHAR(64)  NOT NULL   FK → station.station_id
timestamp           TIMESTAMPTZ  NOT NULL
temperature_c       NUMERIC(7,3)
pressure_hpa        NUMERIC(8,3)
relative_humidity_pct NUMERIC(6,3)
device_id           VARCHAR(64)
firmware_version    VARCHAR(32)
sampling_interval_s INTEGER
communication_status VARCHAR(16)
battery_v           NUMERIC(5,3)
edge_state          VARCHAR(16)  -- escalation level only: NORMAL / SUSPICIOUS / CRITICAL
                                 --   (data-availability is tracked per-channel below, not here —
                                 --   the two axes are kept separate per PRD Section 1 channel-aware status model)
t_availability      VARCHAR(16)  -- COMPLETE / PARTIAL / MISSING / OFFLINE (PRD Section 1 availability axis)
p_availability      VARCHAR(16)  -- COMPLETE / PARTIAL / MISSING / OFFLINE
rh_availability     VARCHAR(16)  -- COMPLETE / PARTIAL / MISSING / OFFLINE
packet_bytes        INTEGER
ingestion_ts        TIMESTAMPTZ  DEFAULT NOW()

INDEX: (station_id, timestamp DESC)
INDEX: (timestamp DESC)
CONSTRAINT: CHECK (temperature_c BETWEEN -100 AND 100)
CONSTRAINT: CHECK (pressure_hpa BETWEEN 300 AND 1100)
CONSTRAINT: CHECK (relative_humidity_pct BETWEEN 0 AND 100)
DB TRIGGER: BEFORE UPDATE OR DELETE → RAISE EXCEPTION 'raw_observation is immutable'
-- Retention policy (Phase-1 decision, option a, now formalized in PRD Section 3
-- RETENTION POLICY): rows here are heartbeat samples, escalated full
-- packets and periodic VALID-only sync batches; full-rate NORMAL
-- telemetry never reaches this table (see Section 7 of this document,
-- END-TO-END DATA FLOW, for the full raw-retention policy).

──────────────────────────────────────────────────────────────────
TABLE: qc_event
──────────────────────────────────────────────────────────────────
id                  BIGSERIAL PRIMARY KEY
raw_obs_id          BIGINT       NOT NULL   FK → raw_observation.id
station_id          VARCHAR(64)  NOT NULL   FK → station.station_id
timestamp           TIMESTAMPTZ  NOT NULL
anomaly_score       NUMERIC(6,4)
severity            VARCHAR(16)  -- NORMAL / SUSPICIOUS / CRITICAL
observation_state   VARCHAR(20)  -- VALID / SUSPECT / FAULT / RECONSTRUCTED / UNRESOLVED / DO_NOT_HEAL
weather_score       NUMERIC(6,4)
fault_score         NUMERIC(6,4)
confidence          NUMERIC(6,4)
root_cause          VARCHAR(64)  -- spike / freeze / drift / noise / telemetry_loss / combined
physics_evidence    JSONB        -- {quality_p, residuals, constraint_violations}
temporal_evidence   JSONB        -- {quality_t, zscore, cusum_sp, cusum_sm, persistence}
spatial_evidence    JSONB        -- {quality_s, kriging_residual, neighbour_count, outage_signal}
behaviour_evidence  JSONB        -- {quality_d, cross_channel, variance, fingerprint_match}
attribution         JSONB        -- leave-one-family-out counterfactual scores
ml_label            VARCHAR(32)
ml_confidence       NUMERIC(6,4)
model_version_id    INTEGER      FK → model_version.id
created_at          TIMESTAMPTZ  DEFAULT NOW()

INDEX: (station_id, timestamp DESC)
INDEX: (observation_state, timestamp DESC)
INDEX: (severity, timestamp DESC)

──────────────────────────────────────────────────────────────────
TABLE: trusted_observation
──────────────────────────────────────────────────────────────────
id                  BIGSERIAL PRIMARY KEY
raw_obs_id          BIGINT       NOT NULL   FK → raw_observation.id
qc_event_id         BIGINT       FK → qc_event.id
station_id          VARCHAR(64)  NOT NULL
timestamp           TIMESTAMPTZ  NOT NULL
t_trusted           NUMERIC(7,3)
p_trusted           NUMERIC(8,3)
rh_trusted          NUMERIC(6,3)
t_source            VARCHAR(20)  -- RAW / KRIGING / RIDGE / CLIMATOLOGY / IMPUTED
p_source            VARCHAR(20)  --   IMPUTED = channel's raw_observation.*_availability
rh_source           VARCHAR(20)  --   was MISSING (never observed); KRIGING/RIDGE/
                                 --   CLIMATOLOGY = channel WAS observed but judged
                                 --   untrustworthy and reconstructed. Never conflate
                                 --   the two (PRD Section 1).
t_uncertainty       NUMERIC(7,4)
p_uncertainty       NUMERIC(7,4)
rh_uncertainty      NUMERIC(7,4)
physics_validated   BOOLEAN      NOT NULL
reconstruction_reason TEXT
confidence          NUMERIC(6,4)
created_at          TIMESTAMPTZ  DEFAULT NOW()

INDEX: (station_id, timestamp DESC)

──────────────────────────────────────────────────────────────────
TABLE: sensor_health
──────────────────────────────────────────────────────────────────
id                  BIGSERIAL PRIMARY KEY
station_id          VARCHAR(64)  NOT NULL   FK → station.station_id
timestamp           TIMESTAMPTZ  NOT NULL
health_score        NUMERIC(5,2) -- 0.00 to 100.00
cusum_sp            NUMERIC(10,4)
cusum_sm            NUMERIC(10,4)
anomaly_burden      NUMERIC(6,4) -- rolling anomaly fraction
reconstruction_freq NUMERIC(6,4) -- rolling reconstruction fraction
spatial_residual    NUMERIC(7,4)
maintenance_status  VARCHAR(32)  -- HEALTHY / MONITOR / WARNING / MAINTENANCE_REQUIRED / FAILED
maintenance_reason  TEXT
created_at          TIMESTAMPTZ  DEFAULT NOW()

INDEX: (station_id, timestamp DESC)
PARTIAL INDEX: (station_id) WHERE maintenance_status != 'HEALTHY'

──────────────────────────────────────────────────────────────────
TABLE: station
──────────────────────────────────────────────────────────────────
station_id          VARCHAR(64)  PRIMARY KEY
latitude            NUMERIC(10,7) NOT NULL
longitude           NUMERIC(10,7) NOT NULL
elevation_m         NUMERIC(8,2)
region              VARCHAR(64)
device_id           VARCHAR(64)
firmware_version    VARCHAR(32)
sampling_interval_s INTEGER
api_key_hash        VARCHAR(256) -- bcrypt hash of device API key
is_active           BOOLEAN      DEFAULT TRUE
registered_at       TIMESTAMPTZ  DEFAULT NOW()
updated_at          TIMESTAMPTZ

INDEX: (region)
INDEX: (latitude, longitude)

──────────────────────────────────────────────────────────────────
TABLE: model_version
──────────────────────────────────────────────────────────────────
id                  SERIAL PRIMARY KEY
model_name          VARCHAR(64)  -- classifier_rf / classifier_lgbm / ridge_T / etc.
version_tag         VARCHAR(32)
git_sha             VARCHAR(40)
trained_at          TIMESTAMPTZ
data_status_filter  VARCHAR(16)  -- always 'VALID' (training lineage rule)
data_date_range     TSTZRANGE
metric_snapshot     JSONB        -- F1, AUPRC, MCC at training time
artefact_path       VARCHAR(256)
is_active           BOOLEAN      DEFAULT FALSE
created_at          TIMESTAMPTZ  DEFAULT NOW()

──────────────────────────────────────────────────────────────────
TABLE: users
──────────────────────────────────────────────────────────────────
id                  SERIAL PRIMARY KEY
username            VARCHAR(64)  UNIQUE NOT NULL
email               VARCHAR(128) UNIQUE
password_hash       VARCHAR(256) -- bcrypt
role                VARCHAR(16)  -- VIEWER / ANALYST / ADMIN
is_active           BOOLEAN      DEFAULT TRUE
created_at          TIMESTAMPTZ  DEFAULT NOW()
last_login          TIMESTAMPTZ


====================================================================
SECTION 5 — API STRUCTURE
====================================================================

Base URL:   https://<host>/api/v1
WebSocket:  wss://<host>/ws/live

All responses: JSON  |  All timestamps: ISO 8601 UTC

──────────────────────────────────────────────────────────────────
AUTH ENDPOINTS  (no version prefix)
──────────────────────────────────────────────────────────────────
POST   /auth/login              Login → {access_token, refresh_token}
POST   /auth/refresh            Refresh access token
POST   /auth/logout             Invalidate refresh token
POST   /auth/api-keys           Admin: issue device API key for station_id

──────────────────────────────────────────────────────────────────
SYSTEM ENDPOINTS
──────────────────────────────────────────────────────────────────
GET    /health                  Liveness probe  → {status: "ok"}
GET    /readiness               Readiness probe → {status, db, queue, workers}
GET    /version                 → {version, git_sha, model_versions[]}

──────────────────────────────────────────────────────────────────
INGESTION  (device auth: ApiKey header)
──────────────────────────────────────────────────────────────────
POST   /api/v1/observations     Submit observation from ESP32
  Body: ObservationIn
  Response: 202 {raw_obs_id, queued_state}

──────────────────────────────────────────────────────────────────
OBSERVATIONS  (JWT required, VIEWER+)
──────────────────────────────────────────────────────────────────
GET    /api/v1/observations/raw
  Query: station_id, from, to, limit, offset
  Response: Page<RawObservationOut>

GET    /api/v1/observations/raw/:id
  Response: RawObservationOut

GET    /api/v1/observations/trusted
  Query: station_id, from, to, state, limit, offset
  Response: Page<TrustedObservationOut>

──────────────────────────────────────────────────────────────────
ANOMALIES / QC EVENTS  (JWT required, VIEWER+)
──────────────────────────────────────────────────────────────────
GET    /api/v1/anomalies
  Query: station_id, severity, state, from, to, limit, offset
  Response: Page<QCEventOut>

GET    /api/v1/anomalies/:id
  Response: QCEventOut  (full evidence chain + attribution)

GET    /api/v1/anomalies/feed/latest
  Query: limit (default 50)
  Response: QCEventOut[]  (most recent, all stations)

──────────────────────────────────────────────────────────────────
STATIONS  (JWT required)
──────────────────────────────────────────────────────────────────
GET    /api/v1/stations                     → StationOut[]  (VIEWER+)
GET    /api/v1/stations/:id                 → StationOut    (VIEWER+)
GET    /api/v1/stations/:id/health          → SensorHealthOut[] (VIEWER+)
GET    /api/v1/stations/:id/health/latest   → SensorHealthOut  (VIEWER+)
PATCH  /api/v1/stations/:id                 → update metadata  (ADMIN)
GET    /api/v1/stations/network/summary     → NetworkSummaryOut (VIEWER+)
  Response: {total, healthy, warning, faulty, unresolved, maintenance_required}

──────────────────────────────────────────────────────────────────
HEALING AUDIT  (JWT required, VIEWER+)
──────────────────────────────────────────────────────────────────
GET    /api/v1/healing
  Query: station_id, from, to, source (KRIGING/RIDGE/CLIMATOLOGY), limit
  Response: Page<HealingAuditOut>

GET    /api/v1/healing/:obs_id
  Response: HealingAuditOut
  Fields: raw_value, trusted_value, delta, source, confidence,
          uncertainty, physics_validated, reconstruction_reason,
          method, evidence_count, evidence_quality,
          trusted_predictor_count, neighbour_trust_summary,
          physics_validation_result, temporal_validation_result

  Healing contract (PRD Section 18): every healing method returns one common
  structure — predicted_value, uncertainty_interval/prediction_std,
  method, evidence_count, evidence_quality, trusted_predictor_count,
  neighbour_trust_summary, physics_validation_result,
  temporal_validation_result — recorded on qc_event (evidence/
  attribution JSONB) and trusted_observation (per-channel status);
  surfaced here so False-Healing Rate and Unsafe-Healing Rate (PRD Section 31)
  stay computable from the audit trail.
──────────────────────────────────────────────────────────────────
ENERGY  (JWT required, VIEWER+)
──────────────────────────────────────────────────────────────────
GET    /api/v1/energy/metrics
  Query: station_id, from, to
  Response: EnergyMetricsOut
  Fields: total_obs, edge_decisions, cloud_escalations,
          total_bytes, baseline_bytes, energy_saving_pct (measured)

──────────────────────────────────────────────────────────────────
BENCHMARKS  (JWT required, ANALYST+)
──────────────────────────────────────────────────────────────────
POST   /api/v1/benchmarks/run
  Body: {benchmark_config}  → 202, benchmark_run_id
GET    /api/v1/benchmarks/:run_id
  Response: BenchmarkResultOut (precision, recall, F1, AUPRC, MCC,
            EWPR, PHVR, healing_MAE, healing_RMSE, false_alarms_per_1000,
            latency_p50_p95_p99, energy_saving)

──────────────────────────────────────────────────────────────────
WEBSOCKET  (JWT token in query param: ?token=<JWT>)
──────────────────────────────────────────────────────────────────
WS /ws/live
  Server pushes QCEventOut messages in real time as QC completes.
  Message format: {"type": "qc_event", "data": QCEventOut}
  Client can send: {"type": "subscribe", "station_ids": [...]}
  Heartbeat ping/pong every 30 s.


====================================================================
SECTION 6 — AUTHENTICATION FLOW
====================================================================

──────────────────────────────────────────────────────────────────
6A. HUMAN USER AUTH (Dashboard / API consumers)
──────────────────────────────────────────────────────────────────

User submits username + password
  |
  v
POST /auth/login
  |
  | 1. bcrypt verify password_hash
  | 2. Check is_active = TRUE
  | 3. Issue:
  |      access_token:  JWT  (HS256, 15-min TTL)
  |                     Payload: {sub: user_id, role: VIEWER/ANALYST/ADMIN, exp}
  |      refresh_token: opaque UUID stored in DB (7-day TTL)
  | 4. Update last_login
  |
  v
Client stores: access_token in memory, refresh_token in httpOnly cookie

Subsequent requests:
  Authorization: Bearer <access_token>
  |
  v
FastAPI dependency (dependencies.py → get_current_user)
  |
  | Decode + verify JWT signature and exp
  | Extract role → RBAC check per endpoint
  |

Token expiry:
  |
  | Axios interceptor catches 401
  | POST /auth/refresh  {refresh_token in cookie}
  | Receive new access_token
  | Retry original request
  |

RBAC roles:
  VIEWER   → GET endpoints only
  ANALYST  → + benchmark trigger, data export
  ADMIN    → + station PATCH, user management, API key issuance

──────────────────────────────────────────────────────────────────
6B. ESP32 DEVICE AUTH
──────────────────────────────────────────────────────────────────

Admin issues API key for station via POST /auth/api-keys
  |
  | API key stored as bcrypt hash in station.api_key_hash
  | Raw key returned once — admin must store securely
  |
  v
ESP32 sends:  Authorization: ApiKey <raw_key>
  |
  v
api_key.py dependency:
  | 1. Look up station by the station_id in request body
  | 2. bcrypt verify raw_key vs station.api_key_hash
  | 3. Extract station_id for downstream use
  | 4. If invalid → 401 with structured error log
  |
  v
Observation ingested under authenticated station_id

Key rotation: Admin issues new key → old key immediately invalid
              ESP32 firmware update required to use new key

──────────────────────────────────────────────────────────────────
6C. WEBSOCKET AUTH
──────────────────────────────────────────────────────────────────

Client connects:  wss://<host>/ws/live?token=<access_token>
  |
  v
ws/live_feed.py:
  | 1. Extract token from query param
  | 2. Verify JWT (same logic as HTTP auth)
  | 3. If invalid → close WebSocket with 4001 code
  | 4. If valid → register client; begin streaming
  |
  v
Access token expiry during live session:
  | Client sends: {"type": "refresh", "access_token": "<new_token>"}
  | Server re-verifies and continues session


====================================================================
SECTION 7 — END-TO-END DATA FLOW
====================================================================

[ESP32 Edge Device]
  |  T/P/RH reading from sensor (every sampling_interval seconds)
  |  Fixed-point edge QC:
  |    Features A–G evaluated on ring buffer
  |    → EdgeState: NORMAL / SUSPICIOUS / CRITICAL / MISSING
  |      (MISSING = cycle with no usable sample — device-internal only; never
  |      stored in raw_observation.edge_state (escalation-only per Section 4);
  |      absence is carried by the per-channel t/p/rh_availability columns)
  |  Adaptive transmission:
  |    NORMAL    → heartbeat payload (minimal bytes)
  |    SUSPICIOUS→ full observation + context window
  |    CRITICAL  → high-resolution + priority flag
  |  HTTPS POST /api/v1/observations  [ApiKey auth]
  |  If unreachable → buffer locally → PENDING_VERIFICATION
  |    → retry with exponential backoff
  |    → process buffered backlog in timestamp order on reconnect
  |  Raw-retention policy (Phase-1 decision — option (a), edge-local):
  |    authoritative full-resolution raw lives HERE in a bounded
  |    per-station store; NORMAL observations never leave the edge at
  |    full rate
  |  Periodic VALID-only sync (off-peak, batched): ships
  |    full-resolution VALID history centrally for Tier-2/Tier-3
  |    fitting (PRD Section 12 lineage rule) and central state replay; oldest
  |    local data pruned after export
  v
[FastAPI Ingestion — Layer 0]
  |  Pydantic v2 schema validation
  |  INSERT raw_observation (append-only; immutability trigger)
  |    rows = heartbeat samples + escalated full packets + periodic
  |    sync batches — never full-rate NORMAL telemetry (policy above)
  |  Enqueue to asyncio.Queue (CRITICAL → priority lane)
  |  202 Accepted → ESP32
  v
[asyncio QC Dispatcher]
  |  NORMAL   → skip central QC; record heartbeat energy metrics
  |  SUSPICIOUS / CRITICAL → dispatch to worker pool
  v
[QC Worker Pool — ≥2 stateless replicas]
  |  Calls orchestrator.process_observation(obs)
  v
[Concurrent Evidence Layer]
  |  asyncio.gather:
  |    physics_qc()       PhysicsEvidence
  |    temporal_qc()      TemporalEvidence + CUSUM
  |    spatial_qc()       SpatialEvidence (cached variogram)
  |    sensor_behaviour() BehaviourEvidence
  v
[Evidence Quality & Trust Layer]
  |  quality_p/t/s/d/h scoring
  |  trusted_predictor_mask
  |  regional_outage_signal check
  v
[Hypothesis Engine]
  |  W and F scores computed
  |  regional_outage_signal adjusts confidence
  |  PRESERVE / DIAGNOSE / UNRESOLVED
  v
[Counterfactual Attribution]
  |  Leave-one-family-out scores (NOT SHAP)
  v
[Healing Cascade — only if DIAGNOSE]
  |  fingerprints + ML classifier
  |  confidence_gate (5 conditions)
  |  Heal per faulted channel only (PRD Sections 1 and 18) — healthy channels keep
  |    their raw value; predictors must pass the trusted-predictor
  |    mask (PRD Section 12): a suspect channel never heals itself or derived
  |    channels
  |  Tier-1 kriging (cached variogram)
  |    → Tier-2 Ridge (VALID history only)
  |    → Tier-3 climatology (VALID history only)
  |  physics_projection + constraint gate
  |  → RECONSTRUCTED or DO_NOT_HEAL
  v
[Persist Results]
  |  INSERT qc_event (full evidence + attribution + model_version_id)
  |  INSERT trusted_observation
  |  UPSERT sensor_health
  v
[WebSocket Broadcast]
  |  QCEventOut pushed to all /ws/live subscribers
  v
[Background Tasks — independent loops]
  |  variogram_cache: hourly refresh
  |  outage_monitor: 30s region fraction check
  |  health_updater: 5min sensor_health recalculation
  v
[Dashboard — React frontend]
  |  WS live feed: AnomalyFeed, NetworkHealth updated in real time
  |  REST polling: station health, energy, healing audit
  |  On anomaly click: EvidenceDetail fetches full chain
  |  StationMap: colour-coded health markers


====================================================================
SECTION 8 — SECURITY RISKS & MITIGATIONS
====================================================================

RISK S1: ESP32 API key compromise
  Impact:    Attacker injects false observations under a valid station_id
  Severity:  HIGH
  Mitigation:
    - API keys stored as bcrypt hashes (never plaintext in DB)
    - HTTPS-only ingestion (no plaintext HTTP)
    - Per-device rate limiting (rate_limit.py middleware)
    - Key rotation: immediate invalidation + ESP32 firmware OTA
    - Input schema strictly validated; out-of-range values rejected
    - Immutable raw_observation trigger means injected records are
      permanently visible for audit even after detection

RISK S2: JWT token theft (dashboard user)
  Impact:    Attacker reads sensitive operational data; no write paths except ADMIN
  Severity:  MEDIUM
  Mitigation:
    - 15-min access token TTL limits exposure window
    - Refresh token in httpOnly cookie (not accessible to JS)
    - WebSocket token passed in query param — enforce TLS, short TTL
    - Role-based: VIEWER cannot trigger benchmarks or write data

RISK S3: SQL injection via observation payload
  Impact:    DB corruption or data exfiltration
  Severity:  HIGH (if not mitigated)
  Mitigation:
    - All DB access via SQLAlchemy ORM with parameterised queries
    - Pydantic v2 strict schema rejects unexpected fields
    - No raw SQL strings in codebase (enforced by ruff custom rule)

RISK S4: Healing feedback loop corrupting model training data
  Impact:    Tier-2/Tier-3 models drift over time; detection quality degrades silently
  Severity:  HIGH (architectural)
  Mitigation:
    - training_lineage.py enforces VALID-status-only filter on all
      model fitting queries (Rule 11)
    - model_version table records data_status_filter for audit
    - CI regression test asserts training query never touches
      RECONSTRUCTED/IMPUTED rows

RISK S5: Single central QC process failure stalls SUSPICIOUS/CRITICAL queue
  Impact:    Anomalies not processed; false appearance of normality
  Severity:  HIGH (architectural)
  Mitigation:
    - ≥2 stateless worker replicas behind asyncio.Queue
    - ESP32 PENDING_VERIFICATION buffer with retry/backoff
    - /readiness endpoint exposes worker pool health; Docker restarts on failure
    - CRITICAL preempts SUSPICIOUS in queue — worst case, SUSPICIOUS may queue
      but CRITICAL processing is never blocked by SUSPICIOUS backlog

RISK S6: Variogram cache staleness causing incorrect kriging weights
  Impact:    Spatial evidence biased; healing quality degrades
  Severity:  MEDIUM
  Mitigation:
    - Cache invalidated early when trusted-neighbour set changes materially
    - Hourly refresh runs regardless of change detection
    - Kriging uncertainty returned to caller; high uncertainty → healing blocked

RISK S7: Correlated regional outage misclassified as N independent sensor faults
  Impact:    EWPR drops; genuine extreme events marked FAULT + incorrectly healed
  Severity:  HIGH (accuracy)
  Mitigation:
    - regional_outage.py tracks fraction of region OFFLINE/PARTIAL in rolling window
    - outage_signal biases hypothesis engine toward PRESERVE/UNRESOLVED
    - DO_NOT_HEAL not bypassed: confidence gate still enforced

RISK S8: WebSocket connection flood (DoS)
  Impact:    Server memory exhaustion; real-time feed degraded
  Severity:  MEDIUM
  Mitigation:
    - JWT auth required before WS upgrade
    - Max concurrent WS connections per IP (configurable limit)
    - Heartbeat ping/pong: drop silent connections after timeout

RISK S9: Benchmark results presented as field accuracy
  Impact:    Misleading judge claims; credibility loss
  Severity:  LOW (operational) / HIGH (for SIH presentation)
  Mitigation:
    - Rule 9 enforced in codebase: benchmark output tagged synthetic
    - Final presentation template blocks any claim not tagged [MEASURED]
    - Benchmark runner records injection seed and config for reproducibility

RISK S10: Raw observation accidental overwrite
  Impact:    Permanent loss of scientific ground truth; system no longer auditable
  Severity:  CRITICAL
  Mitigation:
    - DB-level trigger RAISES EXCEPTION on UPDATE or DELETE to raw_observation
    - SQLAlchemy model has no update() method exposed
    - CI test asserts trigger is present on every migration


====================================================================
SECTION 9 — PERFORMANCE RISKS & MITIGATIONS
====================================================================

RISK P1: Sequential evidence computation inflates P95/P99 latency
  Impact:    Real-time score degrades; CRITICAL path too slow
  Severity:  HIGH
  Mitigation:
    - asyncio.gather fires all 4 evidence families concurrently (PRD Section 25)
    - End-to-end latency = max(physics, temporal, spatial, behaviour)
      not sum — typically bounded by spatial (~kriging solve time)
    - Per-stage P50/P95/P99 instrumented; CI gate fails if P99 > threshold

RISK P2: Kriging variogram refitting per observation
  Impact:    O(N³) covariance solve per escalated observation; CPU spike under burst
  Severity:  HIGH at scale
  Mitigation:
    - Variogram cached per station-neighbourhood (PRD Section 19)
    - Per-observation: only O(N) weight solve against cached structure
    - Hourly background refresh; early invalidation on neighbour change

RISK P3: Correlated burst escalation saturates worker pool
  Impact:    Queue depth grows; CRITICAL latency spikes during real weather events
  Severity:  HIGH (exactly when the system matters most)
  Mitigation:
    - CRITICAL preempts SUSPICIOUS queue head
    - Worker pool sized for worst-case regional burst (30–50% simultaneous
      escalation fraction), not average load (PRD Section 27)
    - Load signal (fleet SUSPICIOUS/CRITICAL fraction) exposed on /readiness
    - Scalability test includes burst scenario before submission

RISK P4: PostgreSQL contention on high-volume INSERT during burst
  Impact:    Ingestion latency spikes; 202 response delayed; ESP32 retries pile up
  Severity:  MEDIUM
  Mitigation:
    - raw_observation: append-only, no row locking needed
    - Connection pool (asyncpg) sized for burst concurrency
    - Batch insert for NORMAL heartbeats (group into 10-obs batches)
    - Phase 2: UNLOGGED table option for raw_observation if latency critical

RISK P5: WebSocket fan-out memory cost at scale
  Impact:    Broadcasting to many connected dashboard clients strains server RAM
  Severity:  LOW (demo scale) / MEDIUM (production scale)
  Mitigation:
    - Client-side subscribe filter by station_ids limits broadcast scope
    - asyncio broadcast is non-blocking; slow clients dropped gracefully
    - Phase 2: Redis pub/sub fan-out replaces in-process broadcast

RISK P6: ML classifier inference latency on every DIAGNOSE branch
  Impact:    Adds latency to already-expensive SUSPICIOUS/CRITICAL path
  Severity:  MEDIUM
  Mitigation:
    - RandomForest / LightGBM inference is microsecond-range for small models
    - Models kept in-process memory (loaded at startup); no inter-process call
    - Warm-up inference at startup validates load time before first real observation

RISK P7: Dashboard re-render thrash from high-frequency WS events
  Impact:    Browser CPU spikes; UI freezes during burst
  Severity:  LOW
  Mitigation:
    - liveStore throttles re-renders: batches WS events into 500ms windows
    - AnomalyFeed virtualised list (react-virtual); only visible rows rendered
    - React.memo on EvidenceBar, HypothesisScore (pure props, no unnecessary re-render)


====================================================================
END OF AtmoSense AI — COMPLETE SYSTEM ARCHITECTURE
====================================================================
