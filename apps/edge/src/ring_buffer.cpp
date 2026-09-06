/* FixedRingBuffer — fixed-point circular buffer with insertion-sort median
 * and integer MAD for the ESP32 edge gate.
 *
 * All values are stored in the caller's fixed-point units (e.g. ×10 for
 * temperature). No floating-point arithmetic anywhere in this file.
 *
 * Integer square-root (Newton-Raphson) is provided for the rare caller
 * that genuinely needs a materialized std; all threshold comparisons in
 * fixed_point_qc.cpp use squared-domain arithmetic to avoid it.
 */
#include "ring_buffer.h"
#include <string.h>  // memcpy

/* ── Constructor / Destructor ─────────────────────────────────────────── */

FixedRingBuffer::FixedRingBuffer(size_t cap)
    : capacity(cap), head(0), count(0) {
    buffer = new int32_t[capacity];
    sorted  = new int32_t[capacity];
}

FixedRingBuffer::~FixedRingBuffer() {
    delete[] buffer;
    delete[] sorted;
}

/* ── Write ────────────────────────────────────────────────────────────── */

void FixedRingBuffer::push(int32_t value) {
    buffer[head] = value;
    head = (head + 1) % capacity;
    if (count < capacity) count++;
}

/* ── Read helpers ─────────────────────────────────────────────────────── */

size_t FixedRingBuffer::size() const {
    return count;
}

int32_t FixedRingBuffer::get(size_t idx) const {
    /* idx=0 is the oldest sample in the ring */
    if (count == 0) return 0;
    size_t oldest = (head + capacity - count) % capacity;
    return buffer[(oldest + idx) % capacity];
}

/* ── Internal: copy to sorted array (insertion sort, O(n²) but n≤16) ─── */

static void insertion_sort(int32_t* arr, size_t n) {
    for (size_t i = 1; i < n; i++) {
        int32_t key = arr[i];
        size_t j = i;
        while (j > 0 && arr[j - 1] > key) {
            arr[j] = arr[j - 1];
            j--;
        }
        arr[j] = key;
    }
}

/* Fills `sorted` with the ring contents in chronological order, then sorts.
 * Returns the number of valid samples. */
size_t FixedRingBuffer::fill_sorted() const {
    size_t oldest = (head + capacity - count) % capacity;
    for (size_t i = 0; i < count; i++) {
        sorted[i] = buffer[(oldest + i) % capacity];
    }
    insertion_sort(sorted, count);
    return count;
}

/* ── Median ───────────────────────────────────────────────────────────── */

int32_t FixedRingBuffer::get_median() const {
    if (count == 0) return 0;
    size_t n = fill_sorted();
    if (n % 2 == 1) {
        return sorted[n / 2];
    } else {
        /* Average of two middle values, round toward zero */
        return (sorted[n / 2 - 1] + sorted[n / 2]) / 2;
    }
}

/* ── MAD (Median Absolute Deviation) — integer, no sqrt needed ─────────
 *
 * MAD = median( |x_i - median(x)| )
 * Used for spike detection: compare |val - median| > k * MAD directly.
 * No square-root required; the comparison stays in the same integer domain.
 */
int32_t FixedRingBuffer::get_mad() const {
    if (count < 2) return 0;
    int32_t med = get_median();
    /* Build absolute-deviation array in sorted[] temporarily */
    size_t oldest = (head + capacity - count) % capacity;
    for (size_t i = 0; i < count; i++) {
        int32_t dev = buffer[(oldest + i) % capacity] - med;
        sorted[i] = (dev < 0) ? -dev : dev;
    }
    insertion_sort(sorted, count);
    if (count % 2 == 1) {
        return sorted[count / 2];
    } else {
        return (sorted[count / 2 - 1] + sorted[count / 2]) / 2;
    }
}

/* ── Variance (squared-domain, no sqrt) ─────────────────────────────────
 *
 * Returns sum of squared deviations from mean, divided by n.
 * Scaled result: caller must account for the fixed-point scale squared.
 * Used only for reporting; thresholds in fixed_point_qc.cpp compare
 * squared differences directly.
 */
int32_t FixedRingBuffer::get_variance() const {
    if (count < 2) return 0;
    /* Compute mean */
    int32_t sum = 0;
    size_t oldest = (head + capacity - count) % capacity;
    for (size_t i = 0; i < count; i++) {
        sum += buffer[(oldest + i) % capacity];
    }
    int32_t mean = sum / (int32_t)count;
    /* Sum of squared deviations */
    int32_t var_sum = 0;
    for (size_t i = 0; i < count; i++) {
        int32_t dev = buffer[(oldest + i) % capacity] - mean;
        var_sum += dev * dev;
    }
    return var_sum / (int32_t)count;
}

/* ── Integer Newton-Raphson sqrt — for the rare materialized-std caller ─ */
int32_t FixedRingBuffer::isqrt(int32_t n) const {
    if (n <= 0) return 0;
    int32_t x = n;
    int32_t y = (x + 1) / 2;
    while (y < x) {
        x = y;
        y = (x + n / x) / 2;
    }
    return x;
}
