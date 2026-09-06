#include "edge_gate.h"

EdgeState process_edge_gate(const EdgeTelemetry& telemetry) {
    /* Ring buffers are caller-owned per fixed_point_qc.h; as the
     * device-facing wrapper this function owns the persistent history. */
    static FixedRingBuffer temp_buf(SPIKE_WINDOW);
    static FixedRingBuffer pressure_buf(SPIKE_WINDOW);
    static FixedRingBuffer humidity_buf(SPIKE_WINDOW);
    return evaluate_fixed_point_qc(telemetry, temp_buf, pressure_buf, humidity_buf);
}
