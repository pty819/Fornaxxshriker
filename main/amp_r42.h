#pragma once
#include <stdint.h>

#ifdef ACM8816_R42
void amp_r42_init(void);
void amp_r42_hold(void);
void amp_r42_format(uint32_t rate, uint8_t bits);
void amp_r42_frame(void);
#else
static inline void amp_r42_init(void) {}
static inline void amp_r42_hold(void) {}
static inline void amp_r42_frame(void) {}
static inline void amp_r42_format(uint32_t rate, uint8_t bits) { (void)rate; (void)bits; }
#endif
