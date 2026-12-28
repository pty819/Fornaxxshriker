// SPDX-License-Identifier: CC0-1.0
#pragma once

#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

enum { PCM_GAIN_UNITY = 1 << 30 };

// Called only on USB volume changes. The device advertises attenuation only.
static inline int32_t pcm_gain_from_db256(int16_t db256)
{
    if (db256 == INT16_MIN) {
        return 0;
    }
    if (db256 >= 0) {
        return PCM_GAIN_UNITY;
    }
    return (int32_t)lround(PCM_GAIN_UNITY * pow(10.0, db256 / (20.0 * 256)));
}

// Round symmetrically at the sample's actual bit depth.
static inline int32_t pcm_scale(int32_t sample, int32_t gain)
{
    const int64_t product = (int64_t)sample * gain;
    const int64_t half = PCM_GAIN_UNITY / 2;
    return (int32_t)((product + (product < 0 ? -half : half)) / PCM_GAIN_UNITY);
}

// The caller supplies complete stereo frames, with 24-bit PCM left-aligned.
static inline void pcm_apply_gain(uint8_t *buf, size_t len, uint8_t bits, int32_t gain)
{
    if (gain == PCM_GAIN_UNITY) {
        return;
    }
    if (gain == 0) {
        memset(buf, 0, len);
        return;
    }
    if (bits == 16) {
        for (size_t offset = 0; offset < len; offset += sizeof(int16_t)) {
            int16_t sample;
            memcpy(&sample, buf + offset, sizeof(sample));
            sample = (int16_t)pcm_scale(sample, gain);
            memcpy(buf + offset, &sample, sizeof(sample));
        }
    } else {
        for (size_t offset = 0; offset < len; offset += sizeof(int32_t)) {
            int32_t sample;
            memcpy(&sample, buf + offset, sizeof(sample));
            sample = bits == 24 ? pcm_scale(sample / 256, gain) * 256
                                : pcm_scale(sample, gain);
            memcpy(buf + offset, &sample, sizeof(sample));
        }
    }
}
