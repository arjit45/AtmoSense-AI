#ifndef RING_BUFFER_H
#define RING_BUFFER_H

#include <stdint.h>
#include <stddef.h>

class FixedRingBuffer {
public:
    FixedRingBuffer(size_t capacity);
    ~FixedRingBuffer();
    void push(int32_t value);
    int32_t get_median() const;
    int32_t get_variance() const;
private:
    int32_t* buffer;
    size_t capacity;
    size_t head;
    size_t count;
};

#endif // RING_BUFFER_H
