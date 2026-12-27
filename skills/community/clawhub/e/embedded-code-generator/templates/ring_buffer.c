/**
 * @file ring_buffer.c
 * @brief Lock-free SPSC ring buffer implementation (arbitrary capacity).
 *
 * Ownership (the lock-free invariant):
 *   - head     : producer-owned write index, 0..size-1   (RB_Push only)
 *   - tail     : consumer-owned read index,  0..size-1   (RB_Pop only)
 *   - head_seq : producer-owned monotonic push counter   (RB_Push only)
 *   - tail_seq : consumer-owned monotonic pop counter    (RB_Pop only)
 *
 * Occupancy is computed as (rb_size_t)(head_seq - tail_seq) instead of a
 * shared count field; unsigned subtraction wraps correctly as long as
 * occupancy never exceeds @p size. Slot indices are NOT computed as
 * counter %% size: because an arbitrary (non power-of-two) capacity does
 * not divide the unsigned wrap period, index arithmetic would jump on
 * counter wrap. Instead each side keeps its own index and advances it
 * with `(i + 1 == size) ? 0 : i + 1` (see next_index()).
 *
 * OVERWRITE policy is the one exception: when full, the producer must
 * also advance tail/tail_seq (to discard the oldest element). That write
 * touches consumer-owned state, so RB_STRATEGY_OVERWRITE is NOT lock-free
 * across ISR/main contexts unless real critical-section hooks are defined
 * (RB_ENTER_CRITICAL / RB_EXIT_CRITICAL); with the default no-op hooks
 * use it only from one context, or keep RB_STRATEGY_REJECT for ISR
 * producers.
 */

#include "ring_buffer.h"

/* ------------------------------------------------------------------ */
/* Compiler barrier (prevents instruction reordering)                  */
/* ------------------------------------------------------------------ */

#if defined(__GNUC__) || defined(__clang__)
#define RB_BARRIER()  __asm__ __volatile__("" ::: "memory")
#elif defined(__CC_ARM)
#define RB_BARRIER()  __memory_changed()
#else
#define RB_BARRIER()  ((void)0)
#endif

/* Wrap an index inside [0, size) without dividing the counter. */
static rb_size_t next_index(rb_size_t idx, rb_size_t size)
{
    idx++;
    return (idx >= size) ? 0u : idx;
}

/* ================================================================== */
/* Public API                                                          */
/* ================================================================== */

int RB_Init(RB_Handle_t *h, rb_elem_t *buffer, rb_size_t size)
{
    if (h == NULL || buffer == NULL || size == 0u) {
        return RB_ERR_PARAM;
    }

    h->buffer   = buffer;
    h->size     = size;
    h->head     = 0u;
    h->tail     = 0u;
    h->head_seq = 0u;
    h->tail_seq = 0u;
    h->inited   = true;

    return RB_OK;
}

int RB_Push(RB_Handle_t *h, rb_elem_t elem)
{
    rb_size_t head;
    rb_size_t hseq;
    rb_size_t tseq;

    if (h == NULL || !h->inited) {
        return RB_ERR_PARAM;
    }

    RB_ENTER_CRITICAL();

    head = h->head;
    hseq = h->head_seq;
    tseq = h->tail_seq;

    if ((rb_size_t)(hseq - tseq) >= h->size) {
        /* Buffer is full. */
#if RB_STRATEGY == RB_STRATEGY_OVERWRITE
        /* Overwrite oldest: advance tail (discard one element).
         * NOTE: this writes consumer-owned state; see file header:
         * requires real critical-section hooks for ISR/main concurrency. */
        h->tail     = next_index(h->tail, h->size);
        h->tail_seq = tseq + 1u;
#else
        RB_EXIT_CRITICAL();
        return RB_ERR_FULL;
#endif
    }

    /* Write data at the producer-owned index. */
    h->buffer[head] = elem;

    /*
     * Barrier: ensure the data is written BEFORE publishing the new head.
     * This prevents the consumer from seeing a stale/garbage element
     * if interrupts fire between the data write and the index update.
     */
    RB_BARRIER();

    h->head     = next_index(head, h->size);
    h->head_seq = hseq + 1u;

    RB_EXIT_CRITICAL();

    return RB_OK;
}

int RB_Pop(RB_Handle_t *h, rb_elem_t *elem)
{
    rb_size_t head_seq;
    rb_size_t tail;
    rb_size_t tseq;

    if (h == NULL || !h->inited) {
        return RB_ERR_PARAM;
    }

    RB_ENTER_CRITICAL();

    head_seq = h->head_seq;
    tail     = h->tail;
    tseq     = h->tail_seq;

    if ((rb_size_t)(head_seq - tseq) == 0u) {
        RB_EXIT_CRITICAL();
        return RB_ERR_EMPTY;
    }

    /* Read data at the consumer-owned index. */
    if (elem != NULL) {
        *elem = h->buffer[tail];
    }

    RB_BARRIER();

    h->tail     = next_index(tail, h->size);
    h->tail_seq = tseq + 1u;

    RB_EXIT_CRITICAL();

    return RB_OK;
}

int RB_Peek(const RB_Handle_t *h, rb_elem_t *elem)
{
    rb_size_t head_seq;
    rb_size_t tseq;

    if (h == NULL || !h->inited || elem == NULL) {
        return RB_ERR_PARAM;
    }

    RB_ENTER_CRITICAL();

    head_seq = h->head_seq;
    tseq     = h->tail_seq;

    if ((rb_size_t)(head_seq - tseq) == 0u) {
        RB_EXIT_CRITICAL();
        return RB_ERR_EMPTY;
    }

    *elem = h->buffer[h->tail];

    RB_EXIT_CRITICAL();

    return RB_OK;
}

bool RB_IsEmpty(const RB_Handle_t *h)
{
    bool empty;

    if (h == NULL || !h->inited) {
        return true;
    }

    RB_ENTER_CRITICAL();
    empty = ((rb_size_t)(h->head_seq - h->tail_seq) == 0u);
    RB_EXIT_CRITICAL();

    return empty;
}

bool RB_IsFull(const RB_Handle_t *h)
{
    bool full;

    if (h == NULL || !h->inited) {
        return false;
    }

    RB_ENTER_CRITICAL();
    full = ((rb_size_t)(h->head_seq - h->tail_seq) >= h->size);
    RB_EXIT_CRITICAL();

    return full;
}

rb_size_t RB_Count(const RB_Handle_t *h)
{
    rb_size_t count;

    if (h == NULL || !h->inited) {
        return 0u;
    }

    RB_ENTER_CRITICAL();
    count = (rb_size_t)(h->head_seq - h->tail_seq);
    RB_EXIT_CRITICAL();

    return count;
}

rb_size_t RB_Available(const RB_Handle_t *h)
{
    rb_size_t avail;

    if (h == NULL || !h->inited) {
        return 0u;
    }

    RB_ENTER_CRITICAL();
    avail = h->size - (rb_size_t)(h->head_seq - h->tail_seq);
    RB_EXIT_CRITICAL();

    return avail;
}

void RB_Reset(RB_Handle_t *h)
{
    if (h == NULL) {
        return;
    }

    RB_ENTER_CRITICAL();
    h->head     = 0u;
    h->tail     = 0u;
    h->head_seq = 0u;
    h->tail_seq = 0u;
    RB_EXIT_CRITICAL();
}
