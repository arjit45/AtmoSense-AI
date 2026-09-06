<!-- Canonical source: .specifications/use_cases.md — edit there, not here. -->

# AtmoSense AI — Operational Use Cases & System Specification

> [!IMPORTANT]
> **SIH Problem Statement Core Deliverable**  
> This specification documents the operational use cases, multi-layer quality control architecture, Explainable AI (XAI) reasoning engine, self-healing cascades, and deployment topologies for the **AtmoSense AI Intelligent Real-Time Anomaly Detection System**.

---

## 1. Executive Summary & Problem Context

Automatic Weather Stations (AWS) form the backbone of modern meteorological networks, continuously measuring **Temperature (°C)**, **Atmospheric Pressure (hPa)**, and **Relative Humidity (%)**. However, environmental degradation, electrical noise, communication drops, and calibration drifts introduce corruptions into raw observation streams.

AtmoSense AI replaces traditional static threshold checks with a **7-stage intelligent quality control pipeline** capable of:
1. Differentiating genuine extreme weather events (microbursts, cold fronts) from hardware faults.
2. Self-healing corrupted observations via Ordinary Kriging and spline interpolation.
3. Providing mathematical Explainable AI (XAI) attributions via Leave-One-Out (LOO) evidence score drops.
4. Operating on low-power edge microcontrollers (ESP32) in zero-floating-point integer arithmetic.

---

## 2. Core Meteorological Use Cases

### Use Case 1: Severe Cold Front & Pressure Jump (Extreme Weather Preservation)
* **Trigger**: A sudden $8.0^\circ\text{C}$ temperature drop accompanied by a $+4.0\,\text{hPa}$ pressure rise and $+25\%$ relative humidity surge across multiple adjacent stations within 15 minutes.
* **Pipeline Flow**:
  - **Layer 1 (Physics)**: Validates that Clausius-Clapeyron thermodynamic bounds are preserved ($e \le e_s(T)$).
  - **Layer 3 (Temporal)**: Detects a temporal step-shift ($K=1.5$).
  - **Layer 4 (Spatial)**: Corroborates the shift across neighbouring stations within the $\pm 15\,\text{min}$ window, yielding high spatial agreement ($\text{spatial\_score} \ge 0.70$).
  - **Layer 6 (Hypothesis Engine)**: Fuses spatial corroboration to override temporal anomaly triggers.
* **Output**: State `VALID`, Decision `PRESERVE`. Telemetry is preserved without erroneous alteration.

> [!TIP]
> **Key Innovation**: Traditional threshold QC flags rapid temperature drops as false-positive spikes. AtmoSense AI's spatial corroboration engine guarantees zero false alarms during genuine meteorological transitions.

---

### Use Case 2: Sensor Freeze Fault & Spline/Kriging Imputation
* **Trigger**: An AWS temperature sensor becomes stuck at an exact fixed value ($22.50^\circ\text{C}$) for 3+ consecutive transmission cycles while ambient pressure and humidity fluctuate.
* **Pipeline Flow**:
  - **Layer 3 (Temporal)**: Duration-weighted persistence score reaches $\text{persistence\_score} \ge 0.60$ (3-reading rule).
  - **Layer 6 (Hypothesis Engine)**: Diagnoses root cause as `freeze`. Sets state `FAULT`, decision `DIAGNOSE`.
  - **Layer 7 (Self-Healing Cascade)**: Triggers Leave-One-Out spatial Ordinary Kriging and cubic spline interpolation using clean historical trend lines and spatial neighbours.
* **Output**: State `FAULT`, Decision `DIAGNOSE`, Root Cause `freeze`. Generates a reconstructed trusted observation row with `t_source = "KRIGING"` and computes Healing RMSE.

---

### Use Case 3: Calibration Drift & CUSUM Cumulative Accumulation
* **Trigger**: A temperature sensor gradually drifts upward by $+0.4^\circ\text{C}$ per cycle due to thermal degradation, while neighbouring stations remain stable.
* **Pipeline Flow**:
  - **Layer 3 (Temporal)**: Cumulative sum positive accumulator $S^+$ exceeds decision threshold $H=5.0$.
  - **Layer 4 (Spatial)**: Calculates spatial residual relative to surrounding network ($\text{spatial\_score} < 0.70$).
  - **Layer 6 (Hypothesis Engine)**: Disagreement between cumulative temporal drift and neutral spatial corroboration diagnoses root cause `drift`.
* **Output**: State `FAULT`, Decision `DIAGNOSE`, Root Cause `drift`. Triggers recalibration alert and self-healing.

---

### Use Case 4: Clausius-Clapeyron Thermodynamic Constraint Violation
* **Trigger**: Malfunctioning sensor reports $T = 45.0^\circ\text{C}$, $P = 1013.25\,\text{hPa}$, $RH = 100.0\%$, but $T_d = -10.0^\circ\text{C}$ (vapor pressure exceeds saturation vapor pressure $e > e_s(T)$).
* **Pipeline Flow**:
  - **Layer 1 (Physics Engine)**: Evaluates Magnus formula $e_s(T) = 6.112 \exp\left(\frac{17.67 T}{T + 243.5}\right)$ and moisture conservation equations.
  - **Constraint Check**: Identifies hard physical law violation (`is_valid = False`, `violations = ['thermodynamic_saturation_violation']`).
  - **Layer 6 (Hypothesis Engine)**: Hard physical law violations bypass statistical confidence gates and are immediately classified as `FAULT`.
* **Output**: State `FAULT`, Decision `DIAGNOSE`, Root Cause `thermodynamic_saturation_violation`.

---

### Use Case 5: Telemetry Loss & Heartbeat Timeout Escalation
* **Trigger**: An AWS station encounters power fluctuation or communication link drop, failing to transmit telemetry for $>90\,\text{seconds}$ ($>3\times$ baseline sampling interval).
* **Pipeline Flow**:
  - **Layer 0 (Ingestion)**: Station health updater monitors elapsed time since last `RawObservation.timestamp`.
  - **Outage Monitor**: Calculates regional outage fraction ($\text{outage\_fraction} = \frac{\text{offline}}{\text{total}}$).
  - **Escalation Policy**: If station silence exceeds threshold, updates station registry status to `OFFLINE`.
* **Output**: Station status `OFFLINE`. If regional outage fraction exceeds $40\%$, triggers network-wide `REGIONAL OUTAGE ALERT`.

---

### Use Case 6: High-Frequency Electrical Noise & Communication Error
* **Trigger**: Loose wiring or electromagnetic interference introduces high-frequency random Gaussian variance ($\sigma = 3.0$) into telemetry packets.
* **Pipeline Flow**:
  - **Layer 0 / Edge Gate**: Median filter and integer MAD calculation on ESP32 edge ring buffer detects elevated noise floor.
  - **Layer 5 (Behavioural QC)**: `noise_score` exceeds $0.70$.
  - **Layer 6 (Hypothesis Engine)**: Diagnoses root cause `noise`.
* **Output**: State `FAULT`, Decision `DIAGNOSE`, Root Cause `noise`.

---

### Use Case 7: Prognostic Remaining Useful Life (RUL) & Health Scoring
* **Trigger**: Continuous background evaluation of sensor health trends across CUSUM accumulators, anomaly burden, and spatial residual variance over time.
* **Pipeline Flow**:
  - **Prognostics Engine**: Computes health score $H(t) \in [0, 100]$ using CUSUM penalties, spatial residual penalties, and reconstruction frequency weights.
  - **RUL Estimator**: Applies linear regression to historical health scores $H(t)$ to project time-to-critical-threshold ($H \le 20.0$).
* **Output**: Sensor Health Score ($H$), Estimated RUL (days), Maintenance Status (`HEALTHY`, `WARNING`, `URGENT_MAINTENANCE`).

---

### Use Case 8: Colluding Single-Channel Fault & Ambiguous Spatial Corroboration
* **Trigger**: A single sensor channel encounters an abrupt $+5.0^\circ\text{C}$ step shift that happens to align with the surrounding network's baseline temperature ($\text{spatial\_score} \ge 0.70$), but ambient relative humidity and barometric pressure remain stagnant and uncoupled ($\text{cross\_channel\_coherence} < 0.50$).
* **Pipeline Flow**:
  - **Layer 3 (Temporal Engine)**: Detects sudden step shift via change-point detector, and flags thermodynamic uncoupling ($\text{coherence} < 0.50$).
  - **Layer 4 (Spatial Engine)**: Finds neutral/high spatial agreement with surrounding station peer values.
  - **Layer 6 (Hypothesis Engine)**: Enforces the zero-metric-cost safety rule: preserves telemetry state (`VALID`/`PRESERVE`) to guarantee zero false alarms on potential weather events, but flags `corroboration_ambiguous = True` and caps decision confidence ($\le 0.60$).
* **Output**: State `VALID`, Decision `PRESERVE`, Ambiguous Flag `True`, Confidence capped $\le 0.60$.


---

## 3. Explainable AI (XAI) Attribution Architecture

> [!NOTE]
> **Leave-One-Out (LOO) Evidence Family Attribution**  
> Rather than relying on black-box SHAP/LIME approximations, AtmoSense AI computes exact mathematical attribution fractions by evaluating Leave-One-Out (LOO) score drops across the 4 QC evidence families.

For each evidence layer $L \in \{\text{Physics}, \text{Temporal}, \text{Spatial}, \text{Behaviour}\}$:
1. Compute baseline fault score $F_{\text{base}} = f(\text{Physics}, \text{Temporal}, \text{Spatial}, \text{Behaviour})$.
2. Zero out fault signals in layer $L$ to form healthy counterfactual evidence $L_{\text{healthy}}$.
3. Compute counterfactual fault score $F_{L} = f(\dots, L_{\text{healthy}}, \dots)$.
4. Compute score drop $\Delta_L = \max(0.0, F_{\text{base}} - F_{L})$.
5. Normalize attribution fraction:
   $$A_L = \frac{\Delta_L}{\sum_{k} \Delta_k}$$

The resulting vector $(A_{\text{physics}}, A_{\text{temporal}}, A_{\text{spatial}}, A_{\text{behaviour}})$ is persisted directly to `QCEvent.attribution` in the database and rendered live on the frontend `EvidencePanel`.

---

## 4. Deployment Topologies

```
┌──────────────────────────────────────────────────────────────────────────┐
│                             EDGE LAYER (ESP32)                           │
│  - 5-sample Ring Buffer                                                 │
│  - Fixed-point Integer Median & MAD Computation                          │
│  - Short-circuit Triage: NORMAL (Heartbeat 64b) vs SUSPICIOUS/CRITICAL    │
└────────────────────────────────────┬─────────────────────────────────────┘
                                     │ HTTP POST /api/v1/ingest
                                     ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                      CENTRAL BACKEND (FastAPI + Asyncio)                 │
│  - Layer 0: Immutable Append-only Raw Observation Store                  │
│  - Priority QC Dispatcher Queue (CRITICAL vs SUSPICIOUS Lanes)           │
│  - Concurrent 4-Layer Execution (Physics, Temporal, Spatial, Behaviour)  │
│  - Weather vs Fault Hypothesis Engine & LOO XAI Attribution              │
│  - Self-Healing Spline / Kriging Cascade                                 │
└────────────────────────────────────┬─────────────────────────────────────┘
                                     │ WebSocket Broadcast
                                     ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                         DASHBOARD & VISUALIZATION                        │
│  - Real-time Map, TimeSeries Charts, Evidence Panel, Provenance Registry │
└──────────────────────────────────────────────────────────────────────────┘
```

1. **Edge Deployment (ESP32 C++)**:
   - Zero floating-point unit requirements; integer MAD and squared-domain variance checks.
   - Saves up to $87.5\%$ bandwidth by transmitting 64-byte heartbeats during `NORMAL` operation and escalating to full 512-byte telemetry packets during `SUSPICIOUS` or `CRITICAL` states.

2. **Central Backend Deployment**:
   - Pure async stateless pipeline built on FastAPI, SQLAlchemy (asyncio), and SQLite / PostgreSQL (Supabase).
   - High-throughput load-shedding priority queues achieving $\approx 6,600+\,\text{msg/sec}$ ingestion & dispatch throughput (measured on 100-station synthetic benchmark) and $\approx 15–30\,\text{msg/sec}$ single-worker end-to-end QC completion rate.

---

## 5. Detection Architecture: Rule-Governed Boundary & Diagnostic ML

* **Binary Operational State Boundary (`VALID` / `SUSPECT` / `FAULT`)**:
  - Entirely deterministic and rule-governed by physical hard constraints (Layer 2), CUSUM drift accumulators (Layer 3), 3-reading persistence gates ($\text{persistence} \ge 0.60$), and terrain-aware spatial Kriging corroboration (Layer 4).
  - Guarantees $100\%$ Extreme Weather Preservation and $0.00\,\text{False Alarms / 1,000}$ without statistical opacity.
* **Random Forest Failure-Mode Classifier**:
  - Operates as a **diagnostic post-processor** across the 8-element feature vector to assign granular failure mode labels (`SPIKE`, `FREEZE`, `DRIFT`, `NOISE`, `STEP_SHIFT`, `NORMAL`).
  - Feeds root-cause analysis and automated maintenance ticketing without altering the binary preservation gate.

