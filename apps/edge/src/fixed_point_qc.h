#ifndef FIXED_POINT_QC_H
#define FIXED_POINT_QC_H

#include <stdint.h>

enum EdgeState {
    EDGE_NORMAL = 0,
    EDGE_SUSPICIOUS = 1,
    EDGE_CRITICAL = 2
};

struct EdgeTelemetry {
    int32_t temp_c_fp;
    int32_t pressure_hpa_fp;
    int32_t humidity_rh_fp;
};

EdgeState evaluate_fixed_point_qc(const EdgeTelemetry& telemetry);

#endif // FIXED_POINT_QC_H
