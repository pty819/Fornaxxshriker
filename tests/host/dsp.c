#include "audio_dsp.h"
#include "pcm_volume.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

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
        audio_dsp_process((uint8_t *)data, DSP_BLOCK_FRAMES, 16, PCM_GAIN_UNITY);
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
    audio_dsp_process((uint8_t *)zeros, DSP_BLOCK_FRAMES, 32, PCM_GAIN_UNITY);
    assert(audio_dsp_active_revision() == 4);
    audio_dsp_set_rate(44100);
    audio_dsp_process((uint8_t *)zeros, DSP_BLOCK_FRAMES, 32, PCM_GAIN_UNITY);
    assert(audio_dsp_active_revision() == 6);
    for (uint8_t bits = 24; bits <= 32; bits += 8) {
        int32_t audio[] = {123456, -7654321};
        audio_dsp_process((uint8_t *)audio, 1, bits, PCM_GAIN_UNITY);
        assert(audio[0] == 123456 && audio[1] == -7654321);
    }
    const int32_t minus20 = pcm_gain_from_db256(-20 * 256);
    int16_t attenuated[] = {30000, -30000};
    audio_dsp_process((uint8_t *)attenuated, 1, 16, minus20);
    assert(attenuated[0] == 3000 && attenuated[1] == -3000);

    dsp_profile_t raw = {.count = {1, 0}, .bands = {{{.type = DSP_RAW,
        .design_rate = 48000, .coefficients = {0.5, 0, 0, 0, 0}, .enabled = true,
    }}}};
    assert(audio_dsp_prepare(&raw, 7));
    int16_t block[DSP_BLOCK_FRAMES * 2];
    for (int n = 0; n < 8; n++) {
        for (size_t i = 0; i < DSP_BLOCK_FRAMES * 2; i++) block[i] = 10000;
        audio_dsp_process((uint8_t *)block, DSP_BLOCK_FRAMES, 16, PCM_GAIN_UNITY);
    }
    assert(audio_dsp_active_revision() == 7 && audio_dsp_required_rate() == 48000);
    assert(block[0] == 0 && block[1] == 0);
    audio_dsp_set_rate(48000);
    for (size_t i = 0; i < DSP_BLOCK_FRAMES * 2; i++) block[i] = 10000;
    audio_dsp_process((uint8_t *)block, DSP_BLOCK_FRAMES, 16, PCM_GAIN_UNITY);
    assert(block[0] == 5000 && block[1] == 10000);

    raw.bands[0][0].coefficients[3] = -1.99999998;
    raw.bands[0][0].coefficients[4] = 0.99999999;
    assert(!audio_dsp_prepare(&raw, 8)); // Float32 rounds the poles onto the unit circle.
    dsp_profile_t budget = {.count = {4, 0}};
    for (size_t i = 0; i < 4; i++) budget.bands[0][i] = (dsp_band_t){
        .type = DSP_LINKWITZ_RILEY_LOW_PASS, .hz = 800, .order = 8, .enabled = true,
    };
    assert(!audio_dsp_prepare(&budget, 8)); // Four LR8 rows would consume 16 sections.
    budget.bands[0][3].enabled = false;
    assert(audio_dsp_prepare(&budget, 8));
    dsp_profile_t dynamics = {.invert = {true, false}, .compressor = {
        .enabled = true, .threshold_db = -20, .ratio = 4, .attack_ms = 1,
        .release_ms = 20, .makeup_db = 0,
    }};
    assert(audio_dsp_prepare(&dynamics, 9));
    for (int n = 0; n < 32; n++) {
        for (size_t i = 0; i < DSP_BLOCK_FRAMES; i++) {
            block[2*i] = 16384;   // -6.02 dBFS drives both channels.
            block[2*i+1] = 2048;  // Below the threshold.
        }
        audio_dsp_process((uint8_t *)block, DSP_BLOCK_FRAMES, 16, PCM_GAIN_UNITY);
    }
    const double gain = pow(5, -0.75);
    assert(abs(block[0] + (int)lrint(16384 * gain)) <= 2);
    assert(abs(block[1] - (int)lrint(2048 * gain)) <= 2);
    assert(abs(audio_dsp_gain_reduction_centidb() - 1048) <= 2);
    for (int n = 0; n < 100; n++) {
        for (size_t i = 0; i < DSP_BLOCK_FRAMES * 2; i++) block[i] = 2048;
        audio_dsp_process((uint8_t *)block, DSP_BLOCK_FRAMES, 16, PCM_GAIN_UNITY);
    }
    assert(abs(block[0] + 2048) <= 2 && abs(block[1] - 2048) <= 2);
    assert(audio_dsp_gain_reduction_centidb() <= 2);
    // -6 dBFS would trigger the -20 dBFS compressor if volume came after it.
    for (int n = 0; n < 8; n++) {
        for (size_t i = 0; i < DSP_BLOCK_FRAMES * 2; i++) block[i] = 16384;
        audio_dsp_process((uint8_t *)block, DSP_BLOCK_FRAMES, 16, minus20);
    }
    assert(audio_dsp_gain_reduction_centidb() <= 2);
    assert(block[0] == -1638 && block[1] == 1638);

    dynamics.compressor.ratio = 0;
    assert(!audio_dsp_prepare(&dynamics, 10));
    dynamics.compressor.ratio = 4;
    dynamics.bypass = true;
    assert(audio_dsp_prepare(&dynamics, 10));
    for (int n = 0; n < 8; n++) {
        for (size_t i = 0; i < DSP_BLOCK_FRAMES * 2; i++) block[i] = 2048;
        audio_dsp_process((uint8_t *)block, DSP_BLOCK_FRAMES, 16, PCM_GAIN_UNITY);
    }
    assert(block[0] == 2048 && block[1] == 2048 && audio_dsp_gain_reduction_centidb() == 0);
    // Both sides of a fade see the same master gain. No intermediate clipping
    // or rounding: a 2x filter must recover the attenuated low-level sample.
    raw.bands[0][0].coefficients[0] = 2;
    raw.bands[0][0].coefficients[3] = raw.bands[0][0].coefficients[4] = 0;
    assert(audio_dsp_prepare(&raw, 11));
    for (int n = 0; n < 8; n++) {
        for (size_t i = 0; i < DSP_BLOCK_FRAMES * 2; i++) block[i] = 30000;
        audio_dsp_process((uint8_t *)block, DSP_BLOCK_FRAMES, 16, minus20);
        for (size_t i = 0; i < DSP_BLOCK_FRAMES; i++) {
            assert(block[2*i] >= 3000 && block[2*i] <= 6000);
            assert(block[2*i+1] == 3000);
        }
    }
    assert(block[0] == 6000);
    int16_t quiet[] = {4, 4};
    audio_dsp_process((uint8_t *)quiet, 1, 16, minus20);
    assert(quiet[0] == 1 && quiet[1] == 0);
    puts("PASS: master gain before EQ and compression, fade, bypass and single quantization");
    puts("PASS: stereo-linked compressor, release, polarity and bypass");
    puts("PASS: all sample rates, channel isolation, invalid profile, profile swap and bit-preserving bypass");
}
