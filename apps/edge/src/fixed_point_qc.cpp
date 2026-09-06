/* fixed_point_qc.cpp — ESP32 Layer-1 QC checks in integer fixed-point.
 *
 * Design rules (per PRD Section 4 and Q2 design decision):
 *   - Zero floating-point arithmetic.
 *   - All threshold comparisons in squared/MAD domain — no sqrt needed.
 *   - Newton-Raphson isqrt available in ring_buffer but intentionally
 *     unused here; thresholds are restructured to avoid it.
 *   - Ring buffers are caller-owned (static/global on the device) and
 *     passed by reference so the function is unit-testable.
 */
#include "fixed_point_qc.h"
#include "ring_buffer.h"

/* ── Helper: worst of two states ───────────────────────────────────────── */

static EdgeState worst(EdgeState a, EdgeState b) {
    return (a > b) ? a : b;
}

/* ── Check A: Physical range bounds ────────────────────────────────────── */

EdgeState check_range(const EdgeTelemetry& t) {
    /* Hard physical impossibilities → CRITICAL immediately */
    if (t.temp_fp     < TEMP_MIN_FP     || t.temp_fp     > TEMP_MAX_FP)     return EDGE_CRITICAL;
    if (t.pressure_fp < PRESSURE_MIN_FP || t.pressure_fp > PRESSURE_MAX_FP) return EDGE_CRITICAL;
    if (t.humidity_fp < RH_MIN_FP       || t.humidity_fp > RH_MAX_FP)       return EDGE_CRITICAL;
    return EDGE_NORMAL;
}

/* ── Check B: Rate-of-change on temperature ────────────────────────────── */

EdgeState check_rate_of_change(const EdgeTelemetry& t) {
    if (!t.has_prev) return EDGE_NORMAL;   /* No previous reading; cannot compute */
    int32_t delta = t.temp_fp - t.prev_temp_fp;
    if (delta < 0) delta = -delta;         /* |delta| without abs() from stdlib   */
    if (delta > ROC_TEMP_SUSPICIOUS_FP) return EDGE_SUSPICIOUS;
    return EDGE_NORMAL;
}

/* ── Check C: Freeze / stuck-value detection ───────────────────────────── */
/*
 * Detected when max - min of last FREEZE_WINDOW readings is below
 * FREEZE_RANGE_FP.  The ring buffer must have at least FREEZE_WINDOW
 * samples; returns NORMAL otherwise (warmup period).
 */
EdgeState check_freeze(const FixedRingBuffer& buf, int32_t range_limit) {
    size_t n = buf.size();
    if (n < (size_t)FREEZE_WINDOW) return EDGE_NORMAL;

    /* Examine the most-recent FREEZE_WINDOW readings */
    int32_t vmin = buf.get(n - FREEZE_WINDOW);
    int32_t vmax = vmin;
    for (size_t i = n - FREEZE_WINDOW + 1; i < n; i++) {
        int32_t v = buf.get(i);
        if (v < vmin) vmin = v;
        if (v > vmax) vmax = v;
    }
    if ((vmax - vmin) < range_limit) return EDGE_SUSPICIOUS;
    return EDGE_NORMAL;
}

/* ── Check D: Spike via MAD robust z-score ─────────────────────────────── */
/*
 * Comparison (all integer, no sqrt):
 *   |current - median| > k * MAD   → suspicious / critical
 *
 * This is equivalent to a MAD z-score threshold without materialising any
 * square-root. k=3 ≈ 3σ for Gaussian; k=5 → extreme outlier.
 */
EdgeState check_spike(const FixedRingBuffer& buf, int32_t current_fp,
                      int32_t suspicious_k, int32_t critical_k) {
    if (buf.size() < 4) return EDGE_NORMAL;   /* Need enough history */

    int32_t med = buf.get_median();
    int32_t mad = buf.get_mad();
    if (mad == 0) return EDGE_NORMAL;          /* All identical → freeze, not spike */

    int32_t dev = current_fp - med;
    if (dev < 0) dev = -dev;

    /* Compare dev > k * mad using integer multiply (no overflow for ×10 scale) */
    if (dev > critical_k    * mad) return EDGE_CRITICAL;
    if (dev > suspicious_k  * mad) return EDGE_SUSPICIOUS;
    return EDGE_NORMAL;
}

/* ── Primary entry point ────────────────────────────────────────────────── */

EdgeState evaluate_fixed_point_qc(
    const EdgeTelemetry& telemetry,
    FixedRingBuffer& temp_buf,
    FixedRingBuffer& pressure_buf,
    FixedRingBuffer& humidity_buf)
{
    EdgeState result = EDGE_NORMAL;

    /* Run checks in ascending cost order; short-circuit on CRITICAL */

    /* 1. Range */
    result = worst(result, check_range(telemetry));
    if (result == EDGE_CRITICAL) goto done;

    /* 2. Rate-of-change */
    result = worst(result, check_rate_of_change(telemetry));

    /* 3. Freeze on temperature buffer (current value not yet pushed) */
    result = worst(result, check_freeze(temp_buf, FREEZE_RANGE_FP));

    /* 4. Spike on temperature (compare against history before pushing) */
    result = worst(result, check_spike(temp_buf, telemetry.temp_fp,
                                       SPIKE_SUSPICIOUS_K, SPIKE_CRITICAL_K));

done:
    /* Append readings to ring buffers AFTER checks so checks see prior history */
    temp_buf.push(telemetry.temp_fp);
    pressure_buf.push(telemetry.pressure_fp);
    humidity_buf.push(telemetry.humidity_fp);

    return result;
}
