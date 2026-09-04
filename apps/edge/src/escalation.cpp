#include "escalation.h"

bool should_transmit_packet(EdgeState state) {
    return state != EDGE_NORMAL;
}
