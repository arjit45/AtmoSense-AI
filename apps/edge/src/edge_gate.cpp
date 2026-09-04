#include "edge_gate.h"

EdgeState process_edge_gate(const EdgeTelemetry& telemetry) {
    return evaluate_fixed_point_qc(telemetry);
}
