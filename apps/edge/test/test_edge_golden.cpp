/* test_edge_golden.cpp — Golden vector tests for fixed_point_qc.
 *
 * Each test constructs an isolated ring buffer and a well-defined
 * telemetry packet to verify a single QC path.  Tests are order-
 * independent (each has its own buffer).
 */
#include <unity.h>
#include "../src/fixed_point_qc.h"
#include "../src/ring_buffer.h"

/* ── Helpers ────────────────────────────────────────────────────────── */

/* Pre-fill a ring buffer with `n` copies of `val` */
static void fill_buf(FixedRingBuffer& buf, int32_t val, size_t n) {
    for (size_t i = 0; i < n; i++) buf.push(val);
}

/* Build a normal-looking telemetry packet */
static EdgeTelemetry make_normal() {
    EdgeTelemetry t;
    t.temp_fp     = 250;    /* 25.0 °C  */
    t.pressure_fp = 10132;  /* 1013.2 hPa */
    t.humidity_fp = 600;    /* 60.0 % */
    t.prev_temp_fp = 249;
    t.has_prev = true;
    return t;
}

/* ── Golden Vector 1: Normal reading → EDGE_NORMAL ──────────────────── */

void test_golden_normal(void) {
    FixedRingBuffer tb(SPIKE_WINDOW), pb(SPIKE_WINDOW), hb(SPIKE_WINDOW);
    fill_buf(tb, 250, 6);   /* Stable history */
    EdgeTelemetry t = make_normal();
    EdgeState s = evaluate_fixed_point_qc(t, tb, pb, hb);
    TEST_ASSERT_EQUAL(EDGE_NORMAL, s);
}

/* ── Golden Vector 2: Temperature above hard range → EDGE_CRITICAL ──── */

void test_golden_range_violation(void) {
    FixedRingBuffer tb(SPIKE_WINDOW), pb(SPIKE_WINDOW), hb(SPIKE_WINDOW);
    EdgeTelemetry t = make_normal();
    t.temp_fp = 700;   /* 70.0 °C — above TEMP_MAX_FP (600) */
    EdgeState s = evaluate_fixed_point_qc(t, tb, pb, hb);
    TEST_ASSERT_EQUAL(EDGE_CRITICAL, s);
}

/* ── Golden Vector 3: Frozen temperature (5 identical readings) ──────── */

void test_golden_freeze(void) {
    FixedRingBuffer tb(SPIKE_WINDOW), pb(SPIKE_WINDOW), hb(SPIKE_WINDOW);
    /* Push 5 identical readings = freeze condition */
    fill_buf(tb, 225, FREEZE_WINDOW);
    EdgeTelemetry t = make_normal();
    t.temp_fp = 225;   /* Same value again */
    EdgeState s = evaluate_fixed_point_qc(t, tb, pb, hb);
    TEST_ASSERT_EQUAL(EDGE_SUSPICIOUS, s);
}

/* ── Golden Vector 4: Large spike (>3 MAD) → EDGE_SUSPICIOUS ─────────── */

void test_golden_spike_suspicious(void) {
    FixedRingBuffer tb(SPIKE_WINDOW), pb(SPIKE_WINDOW), hb(SPIKE_WINDOW);
    /* Stable history around 250 with small variance */
    int32_t vals[] = {248, 250, 251, 249, 250, 252, 249, 251, 250, 248};
    for (int i = 0; i < 10; i++) tb.push(vals[i]);
    EdgeTelemetry t = make_normal();
    t.temp_fp = 280;   /* +3.0 °C spike — well above 3×MAD for tight cluster */
    EdgeState s = evaluate_fixed_point_qc(t, tb, pb, hb);
    TEST_ASSERT_EQUAL(EDGE_SUSPICIOUS, s);
}

/* ── Golden Vector 5: Extreme spike (>5 MAD) → EDGE_CRITICAL ───────── */

void test_golden_spike_critical(void) {
    FixedRingBuffer tb(SPIKE_WINDOW), pb(SPIKE_WINDOW), hb(SPIKE_WINDOW);
    int32_t vals[] = {248, 250, 251, 249, 250, 252, 249, 251, 250, 248};
    for (int i = 0; i < 10; i++) tb.push(vals[i]);
    EdgeTelemetry t = make_normal();
    t.temp_fp = 400;   /* +15.0 °C extreme spike */
    EdgeState s = evaluate_fixed_point_qc(t, tb, pb, hb);
    TEST_ASSERT_EQUAL(EDGE_CRITICAL, s);
}

/* ── Runner ──────────────────────────────────────────────────────────── */

int main(int argc, char **argv) {
    UNITY_BEGIN();
    RUN_TEST(test_golden_normal);
    RUN_TEST(test_golden_range_violation);
    RUN_TEST(test_golden_freeze);
    RUN_TEST(test_golden_spike_suspicious);
    RUN_TEST(test_golden_spike_critical);
    return UNITY_END();
}
