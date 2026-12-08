#include "iir_design.h"

#include <math.h>
#include <stddef.h>
#include <string.h>

const uint32_t dsp_sample_rates[DSP_RATES] = {44100, 48000, 88200, 96000};

static bool stable(const float coef[5])
{
    // Jury stability test for the actual float32 denominator, not its float64 design.
    return fabs((double)coef[4]) < 1 &&
           1.0 + coef[3] + coef[4] > 0 && 1.0 - coef[3] + coef[4] > 0;
}

static bool supported_rate(uint32_t rate)
{
    for (size_t i = 0; i < DSP_RATES; i++) {
        if (dsp_sample_rates[i] == rate) {
            return true;
        }
    }
    return false;
}

static bool make_biquad(uint32_t type, double hz, double q, double db, uint32_t rate, float coef[5])
{
    if (!isfinite(hz) || hz < 10 || hz > 20000 ||
            !isfinite(q) || q < 0.1 || q > 20 ||
            !isfinite(db) || db < -24 || db > 12) {
        return false;
    }
    const double omega = 2 * 3.14159265358979323846 * hz / rate;
    const double c = cos(omega);
    const double alpha = sin(omega) / (2 * q);
    const double A = pow(10, db / 40);
    double b0, b1, b2, a0, a1, a2;
    switch (type) {
    case DSP_PEAK:
        b0 = 1 + alpha * A; b1 = -2 * c; b2 = 1 - alpha * A;
        a0 = 1 + alpha / A; a1 = b1; a2 = 1 - alpha / A;
        break;
    case DSP_LOW_PASS:
    case DSP_HIGH_PASS:
        b0 = type == DSP_LOW_PASS ? (1 - c) / 2 : (1 + c) / 2;
        b1 = type == DSP_LOW_PASS ? 2 * b0 : -2 * b0;
        b2 = b0;
        a0 = 1 + alpha; a1 = -2 * c; a2 = 1 - alpha;
        break;
    case DSP_NOTCH:
        b0 = 1; b1 = -2 * c; b2 = 1;
        a0 = 1 + alpha; a1 = b1; a2 = 1 - alpha;
        break;
    case DSP_BAND_PASS:
        b0 = alpha; b1 = 0; b2 = -alpha;
        a0 = 1 + alpha; a1 = -2 * c; a2 = 1 - alpha;
        break;
    case DSP_ALL_PASS:
        b0 = 1 - alpha; b1 = -2 * c; b2 = 1 + alpha;
        a0 = b2; a1 = b1; a2 = b0;
        break;
    case DSP_LOW_SHELF:
    case DSP_HIGH_SHELF: {
        const double k = 2 * sqrt(A) * alpha;
        const double p = A + 1, m = A - 1;
        if (type == DSP_LOW_SHELF) {
            b0 = A * (p - m * c + k); b1 = 2 * A * (m - p * c); b2 = A * (p - m * c - k);
            a0 = p + m * c + k; a1 = -2 * (m + p * c); a2 = p + m * c - k;
        } else {
            b0 = A * (p + m * c + k); b1 = -2 * A * (m + p * c); b2 = A * (p + m * c - k);
            a0 = p - m * c + k; a1 = 2 * (m - p * c); a2 = p - m * c - k;
        }
        break;
    }
    default:
        return false;
    }
    coef[0] = b0 / a0; coef[1] = b1 / a0; coef[2] = b2 / a0;
    coef[3] = a1 / a0; coef[4] = a2 / a0;
    return stable(coef);
}

static int butterworth(uint32_t type, double hz, uint32_t rate, uint32_t order, float out[][5])
{
    int section = 0;
    if (order % 2) {
        const double k = tan(3.14159265358979323846 * hz / rate);
        const double b = (type == DSP_LOW_PASS ? k : 1) / (1 + k);
        const float first[5] = {b, type == DSP_LOW_PASS ? b : -b, 0, (k - 1) / (k + 1), 0};
        if (!stable(first)) {
            return 0;
        }
        memcpy(out[section++], first, sizeof(first));
    }
    // Use the lowest-Q sections first to reduce internal peaks.
    for (uint32_t pair = order / 2; pair > 0; pair--) {
        const double angle = (2 * pair - 1) * 3.14159265358979323846 / (2 * order);
        if (!make_biquad(type, hz, 1 / (2 * sin(angle)), 0, rate, out[section++])) {
            return 0;
        }
    }
    return section;
}

int dsp_design_iir(uint32_t type, double hz, double q, double db, uint32_t order,
                   uint32_t rate, const double raw[5], float out[DSP_MAX_TEMPLATE_SECTIONS][5])
{
    if (!supported_rate(rate)) {
        return 0;
    }
    if (type == DSP_RAW) {
        if (!raw) {
            return 0;
        }
        for (size_t i = 0; i < 5; i++) {
            if (!isfinite(raw[i]) || fabs(raw[i]) > 32) {
                return 0;
            }
            out[0][i] = raw[i];
        }
        return stable(out[0]);
    }
    if (type <= DSP_ALL_PASS) {
        return make_biquad(type, hz, q, db, rate, out[0]);
    }
    if (!isfinite(hz) || hz < 10 || hz > 20000) {
        return 0;
    }
    switch (type) {
    case DSP_BUTTERWORTH_LOW_PASS:
    case DSP_BUTTERWORTH_HIGH_PASS:
        if (order < 1 || order > 8) {
            return 0;
        }
        return butterworth(type == DSP_BUTTERWORTH_LOW_PASS ? DSP_LOW_PASS : DSP_HIGH_PASS,
                           hz, rate, order, out);
    case DSP_LINKWITZ_RILEY_LOW_PASS:
    case DSP_LINKWITZ_RILEY_HIGH_PASS: {
        if (order != 2 && order != 4 && order != 8) {
            return 0;
        }
        const int sections = butterworth(
            type == DSP_LINKWITZ_RILEY_LOW_PASS ? DSP_LOW_PASS : DSP_HIGH_PASS,
            hz, rate, order / 2, out);
        if (sections == 0) {
            return 0;
        }
        memcpy(out + sections, out, sections * sizeof(out[0]));
        return 2 * sections;
    }
    default:
        return 0;
    }
}
