#include "ring_buffer.h"

FixedRingBuffer::FixedRingBuffer(size_t cap) : capacity(cap), head(0), count(0) {
    buffer = new int32_t[capacity];
}

FixedRingBuffer::~FixedRingBuffer() {
    delete[] buffer;
}

void FixedRingBuffer::push(int32_t value) {
    buffer[head] = value;
    head = (head + 1) % capacity;
    if (count < capacity) count++;
}

int32_t FixedRingBuffer::get_median() const {
    if (count == 0) return 0;
    return buffer[0];
}

int32_t FixedRingBuffer::get_variance() const {
    return 0;
}
