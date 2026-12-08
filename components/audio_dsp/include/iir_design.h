#pragma once

#include <stdbool.h>
#include <stdint.h>

enum { DSP_MAX_SECTIONS = 15, DSP_MAX_TEMPLATE_SECTIONS = 4, DSP_RATES = 4 };
// The numeric values are shared with the native Rust preview through C FFI.
typedef enum {
    DSP_PEAK, DSP_LOW_SHELF, DSP_HIGH_SHELF, DSP_LOW_PASS, DSP_HIGH_PASS,
    DSP_NOTCH, DSP_BAND_PASS, DSP_ALL_PASS,
    DSP_BUTTERWORTH_LOW_PASS, DSP_BUTTERWORTH_HIGH_PASS,
    DSP_LINKWITZ_RILEY_LOW_PASS, DSP_LINKWITZ_RILEY_HIGH_PASS, DSP_RAW
} dsp_type_t;

extern const uint32_t dsp_sample_rates[DSP_RATES];

// The caller supplies room for four sections. Zero means invalid or unstable.
// Normalized coefficients are [b0, b1, b2, a1, a2], with a0=1.
int dsp_design_iir(uint32_t type, double hz, double q, double db, uint32_t order,
                   uint32_t rate, const double raw[5],
                   float out[DSP_MAX_TEMPLATE_SECTIONS][5]);
