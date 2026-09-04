#include <unity.h>
#include "../src/fixed_point_qc.h"

void test_golden_vector_normal() {
    EdgeTelemetry tel = {2000, 101325, 5000};
    TEST_ASSERT_EQUAL(EDGE_NORMAL, evaluate_fixed_point_qc(tel));
}

int main(int argc, char **argv) {
    UNITY_BEGIN();
    RUN_TEST(test_golden_vector_normal);
    return UNITY_END();
}
