// SPDX-License-Identifier: CC0-1.0
#include <assert.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "pcm_volume.h"

static void check_volume(int16_t db256)
{
    const int32_t gain = pcm_gain_from_db256(db256);
    const double ratio = pow(10.0, db256 / 5120.0);
    assert(fabs((double)gain / PCM_GAIN_UNITY - ratio) <= 0.5 / PCM_GAIN_UNITY);

    int16_t pcm16[] = {INT16_MIN, INT16_MAX, 30000, -30000};
    pcm_apply_gain((uint8_t *)pcm16, sizeof(pcm16), 16, gain);
    assert(labs(pcm16[0] - lround(INT16_MIN * ratio)) <= 1);
    assert(labs(pcm16[1] - lround(INT16_MAX * ratio)) <= 1);
    assert(pcm16[2] == lround(30000 * ratio));
    assert(pcm16[3] == -pcm16[2]);

    int32_t pcm24[] = {INT32_MIN, 0x7fffff00, 256, -256};
    pcm_apply_gain((uint8_t *)pcm24, sizeof(pcm24), 24, gain);
    for (int i = 0; i < 4; ++i) {
        assert((pcm24[i] & 0xff) == 0);
    }
    assert(labs(pcm24[0] / 256 - lround(-8388608 * ratio)) <= 1);
    assert(labs(pcm24[1] / 256 - lround(8388607 * ratio)) <= 1);
    assert(pcm24[2] == -pcm24[3]);

    int32_t pcm32[] = {INT32_MIN, INT32_MAX};
    pcm_apply_gain((uint8_t *)pcm32, sizeof(pcm32), 32, gain);
    assert(fabs(pcm32[0] - INT32_MIN * ratio) <= 1.5);
    assert(fabs(pcm32[1] - INT32_MAX * ratio) <= 1.5);
}

int main(void)
{
    for (int db = -50; db <= 0; ++db) {
        check_volume(db * 256);
    }
    check_volume(-128); // Preserve fractional dB if sent by the host.
    assert(pcm_gain_from_db256(0) == PCM_GAIN_UNITY);
    assert(pcm_gain_from_db256(256) == PCM_GAIN_UNITY);
    assert(pcm_gain_from_db256(INT16_MIN) == 0);
    int16_t pcm[] = {INT16_MIN, INT16_MAX};
    pcm_apply_gain((uint8_t *)pcm, sizeof(pcm), 16, 0);
    assert(pcm[0] == 0 && pcm[1] == 0);
    puts("UAC2 PCM volume tests passed");
    return 0;
}
