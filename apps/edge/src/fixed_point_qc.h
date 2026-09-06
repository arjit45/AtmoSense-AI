#ifndef FIXED_POINT_QC_H
#define FIXED_POINT_QC_H

#include <stdint.h>
#include "ring_buffer.h"

/* ── Fixed-point scale factors (PRD Section 4) ──────────────────────────
 *
 *   Temperature  : T_x10   = T_celsius * 10     (e.g. 25.0 °C → 250)
 *   Pressure     : P_x10   = P_hPa    * 10     (e.g. 1013.25 hPa → 10132)
 *   Humidity     : RH_x10  = RH_pct   * 10     (e.g. 60.0 % → 600)
 *
 * All threshold constants below are in the same ×10 space unless noted.
 */

/* Physical range limits (×10 fixed-point) */
#define TEMP_MIN_FP      (-800)    /* -80.0 °C  */
#define TEMP_MAX_FP       (600)    /*  60.0 °C  */
#define PRESSURE_MIN_FP  (3000)    /* 300.0 hPa */
#define PRESSURE_MAX_FP  (11000)   /* 1100.0 hPa*/
#define RH_MIN_FP           (0)    /*   0.0 %   */
#define RH_MAX_FP        (1000)    /* 100.0 %   */

/* Rate-of-change limit: 10.0 °C / reading (×10 = 100) */
#define ROC_TEMP_SUSPICIOUS_FP  (100)

/* MAD spike thresholds: multiplier applied to integer MAD.
 * Comparison: |val - median| > k * MAD   (all integer, no sqrt)
 */
#define SPIKE_SUSPICIOUS_K   3    /* |z_mad| > 3 → SUSPICIOUS */
#define SPIKE_CRITICAL_K     5    /* |z_mad| > 5 → CRITICAL   */

/* Freeze: ring buffer of last FREEZE_WINDOW readings; detected when
 * max - min < FREEZE_RANGE_FP  (all values identical within noise floor) */
#define FREEZE_WINDOW         5
#define FREEZE_RANGE_FP       2   /* < 0.2 °C spread → frozen  */

/* Spike window: number of recent readings used for median/MAD */
#define SPIKE_WINDOW         10

/* ── Enumerations ────────────────────────────────────────────────────── */

enum EdgeState {
    EDGE_NORMAL     = 0,
    EDGE_SUSPICIOUS = 1,
    EDGE_CRITICAL   = 2
};

/* ── Telemetry packet ────────────────────────────────────────────────── */

struct EdgeTelemetry {
    int32_t temp_fp;        /* Temperature ×10     */
    int32_t pressure_fp;    /* Pressure    ×10     */
    int32_t humidity_fp;    /* Humidity    ×10     */
    int32_t prev_temp_fp;   /* Previous reading ×10 (0 if first) */
    bool    has_prev;       /* false on first reading            */
};

/* ── Public API ──────────────────────────────────────────────────────── */

/* Primary entry point.  Modifies the ring buffers on each call.
 * Returns the worst EdgeState detected across all checks. */
EdgeState evaluate_fixed_point_qc(
    const EdgeTelemetry& telemetry,
    FixedRingBuffer& temp_buf,       /* caller maintains across readings */
    FixedRingBuffer& pressure_buf,
    FixedRingBuffer& humidity_buf
);

/* Individual checks (exposed for unit testing) */
EdgeState check_range(const EdgeTelemetry& t);
EdgeState check_rate_of_change(const EdgeTelemetry& t);
EdgeState check_freeze(const FixedRingBuffer& buf, int32_t range_limit);
EdgeState check_spike(const FixedRingBuffer& buf, int32_t current_fp,
                      int32_t suspicious_k, int32_t critical_k);

#endif // FIXED_POINT_QC_H
