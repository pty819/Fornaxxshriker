#pragma once
#include <assert.h>
#include <stddef.h>
#include <string.h>
typedef struct {
    size_t size;
    unsigned int pending;
    unsigned char data[4096];
} fake_queue_t, *QueueHandle_t;
static inline QueueHandle_t xQueueCreate(unsigned int slots, size_t size)
{
    static fake_queue_t q;
    assert(slots == 1 && size <= sizeof(q.data));
    q.size = size;
    return &q;
}
static inline int xQueueOverwrite(QueueHandle_t q, const void *data)
{
    memcpy(q->data, data, q->size);
    q->pending = 1;
    return pdPASS;
}
static inline int xQueueReceive(QueueHandle_t q, void *data, int wait)
{
    (void)wait;
    if (!q->pending) return 0;
    memcpy(data, q->data, q->size);
    q->pending = 0;
    return pdPASS;
}
static inline unsigned int uxQueueMessagesWaiting(QueueHandle_t q) { return q->pending; }
