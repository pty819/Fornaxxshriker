#include "audio_dsp.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

enum { BLOCKS = 160 };
static void check_peak(uint32_t rate, uint32_t revision)
{
    dsp_profile_t p = {.count = {1, 0}, .bands = {{{
        .type = DSP_PEAK, .hz = 1000, .q = 1, .db = 6, .enabled = true,
    }}}};
    assert(audio_dsp_prepare(&p, revision));
    audio_dsp_set_rate(rate);
    assert(audio_dsp_sample_rate() == rate);
    int16_t data[DSP_BLOCK_FRAMES * 2];
    double left = 0, right = 0;
    for (size_t blk = 0; blk < BLOCKS; blk++) {
        for (size_t i = 0; i < DSP_BLOCK_FRAMES; i++) {
            const double phase = (blk * DSP_BLOCK_FRAMES + i) * 1000.0 / rate * 6.283185307179586;
            data[2*i] = data[2*i+1] = (int16_t)(8000 * sin(phase));
        }
        audio_dsp_process((uint8_t *)data, DSP_BLOCK_FRAMES, 16);
        if (blk > BLOCKS / 2) {
            for (size_t i = 0; i < DSP_BLOCK_FRAMES; i++) {
                left += (double)data[2*i] * data[2*i];
                right += (double)data[2*i+1] * data[2*i+1];
            }
        }
    }
    const double db = 10 * log10(left / right);
    assert(fabs(db - 6.0) < 0.03 && audio_dsp_active_revision() == revision);
    printf("%u Hz: left relative to right = %.4f dB\n", rate, db);
}

int main(void)
{
    assert(audio_dsp_init() == ESP_OK);
    uint32_t rates[] = {44100, 48000, 88200, 96000};
    for (size_t i = 0; i < 4; i++) check_peak(rates[i], i+1);
    dsp_profile_t bad = {.count = {16, 0}};
    assert(!audio_dsp_prepare(&bad, 5));
    const dsp_profile_t bypass = {.bypass = true};
    assert(audio_dsp_prepare(&bypass, 6));
    int32_t zeros[DSP_BLOCK_FRAMES * 2] = {0};
    audio_dsp_process((uint8_t *)zeros, DSP_BLOCK_FRAMES, 32);
    assert(audio_dsp_active_revision() == 4);
    audio_dsp_set_rate(44100);
    audio_dsp_process((uint8_t *)zeros, DSP_BLOCK_FRAMES, 32);
    assert(audio_dsp_active_revision() == 6);
    for (uint8_t bits = 24; bits <= 32; bits += 8) {
        int32_t audio[] = {123456, -7654321};
        audio_dsp_process((uint8_t *)audio, 1, bits);
        assert(audio[0] == 123456 && audio[1] == -7654321);
    }
    puts("PASS: all sample rates, channel isolation, invalid profile, profile swap and bit-preserving bypass");
}
