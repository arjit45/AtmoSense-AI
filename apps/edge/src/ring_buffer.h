#ifndef RING_BUFFER_H
#define RING_BUFFER_H

#include <stdint.h>
#include <stddef.h>

/* Fixed-point circular ring buffer.
 *
 * Values are stored in the caller's fixed-point units (e.g. temperature ×10
 * gives T_x10 = 250 for 25.0 °C).  All arithmetic is integer-only; no FPU
 * instructions are emitted.
 */
class FixedRingBuffer {
public:
    explicit FixedRingBuffer(size_t capacity);
    ~FixedRingBuffer();

    void    push(int32_t value);          /* Append newest sample           */
    size_t  size() const;                 /* Number of samples stored       */
    int32_t get(size_t idx) const;        /* idx=0 → oldest sample          */

    int32_t get_median()   const;         /* Median of stored samples       */
    int32_t get_mad()      const;         /* Median Absolute Deviation      */
    int32_t get_variance() const;         /* Mean squared deviation (scaled)*/
    int32_t isqrt(int32_t n) const;       /* Newton-Raphson integer sqrt    */

private:
    int32_t* buffer;     /* Circular storage                         */
    int32_t* sorted;     /* Scratch space for insertion-sort median  */
    size_t   capacity;
    size_t   head;
    size_t   count;

    size_t fill_sorted() const;           /* Internal: copy + sort into sorted[] */
};

#endif // RING_BUFFER_H
