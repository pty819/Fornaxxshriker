#pragma once
#include <stdint.h>
static inline void vTaskDelay(int time) { (void)time; }
static inline int xTaskCreate(void (*task)(void *), const char *name, int size, void *arg, int prio, void *handle)
{
    (void)task; (void)name; (void)size; (void)arg; (void)prio; (void)handle;
    return pdPASS;
}
