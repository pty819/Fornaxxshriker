#include "audio_dsp.h"

#include <math.h>
#include <stdatomic.h>
#include <string.h>
#include "dsps_biquad.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"

static const uint32_t rates[DSP_RATES] = {44100, 48000, 88200, 96000};
typedef struct {
    uint32_t revision;
    bool bypass;
    float gain;
    size_t count[DSP_CHANNELS];
    float coef[DSP_RATES][DSP_CHANNELS][DSP_BANDS][5];
} bank_t;
typedef struct {
    bank_t bank;
    float state[DSP_CHANNELS][DSP_BANDS][2];
} chain_t;

static QueueHandle_t pending;
static chain_t active, previous;
static size_t rate_index = 1, fade_left;
// Work spaces are owned by the playback task.
static float original[DSP_BLOCK_FRAMES];
// The P4 biquad kernel preloads the next input at the end of each iteration.
static float work_a[DSP_BLOCK_FRAMES + 1], work_b[DSP_BLOCK_FRAMES + 1];
static float current_samples[DSP_BLOCK_FRAMES], old_samples[DSP_BLOCK_FRAMES];
static atomic_uint active_revision, sample_rate = 48000;

static bool make_biquad(const dsp_band_t *band, uint32_t rate, float coef[5])
{
    if (!isfinite(band->hz) || band->hz < 10 || band->hz > 20000 ||
            !isfinite(band->q) || band->q < 0.1 || band->q > 20 ||
            !isfinite(band->db) || band->db < -24 || band->db > 12) {
        return false;
    }
    const double omega = 2 * 3.14159265358979323846 * band->hz / rate;
    const double c = cos(omega);
    const double alpha = sin(omega) / (2 * band->q);
    const double A = pow(10, band->db / 40);
    double b0, b1, b2, a0, a1, a2;
    switch (band->type) {
    case DSP_PEAK:
        b0 = 1 + alpha * A; b1 = -2 * c; b2 = 1 - alpha * A;
        a0 = 1 + alpha / A; a1 = b1; a2 = 1 - alpha / A;
        break;
    case DSP_LOW_PASS:
    case DSP_HIGH_PASS:
        b0 = band->type == DSP_LOW_PASS ? (1 - c) / 2 : (1 + c) / 2;
        b1 = band->type == DSP_LOW_PASS ? 2 * b0 : -2 * b0;
        b2 = b0;
        a0 = 1 + alpha; a1 = -2 * c; a2 = 1 - alpha;
        break;
    case DSP_LOW_SHELF:
    case DSP_HIGH_SHELF: {
        const double k = 2 * sqrt(A) * alpha;
        const double p = A + 1, m = A - 1;
        if (band->type == DSP_LOW_SHELF) {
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
    // Check the actual float32 denominator, including coefficient quantization.
    return fabs((double)coef[4]) < 1 &&
           1.0 + coef[3] + coef[4] > 0 && 1.0 - coef[3] + coef[4] > 0;
}

esp_err_t audio_dsp_init(void)
{
    pending = xQueueCreate(1, sizeof(bank_t));
    active.bank.bypass = true;
    return pending ? ESP_OK : ESP_ERR_NO_MEM;
}

bool audio_dsp_prepare(const dsp_profile_t *profile, uint32_t revision)
{
    if (!isfinite(profile->preamp_db) || profile->preamp_db < -36 || profile->preamp_db > 0) {
        return false;
    }
    // A single producer owns this bank, first at boot and then in the CDC task.
    static bank_t bank;
    memset(&bank, 0, sizeof(bank));
    bank.revision = revision;
    bank.bypass = profile->bypass;
    bank.gain = pow(10, profile->preamp_db / 20);
    for (size_t ch = 0; ch < DSP_CHANNELS; ch++) {
        if (profile->count[ch] > DSP_BANDS) {
            return false;
        }
        for (size_t i = 0; i < profile->count[ch]; i++) {
            const dsp_band_t *band = &profile->bands[ch][i];
            const size_t slot = bank.count[ch];
            for (size_t r = 0; r < DSP_RATES; r++) {
                if (!make_biquad(band, rates[r], bank.coef[r][ch][slot])) {
                    return false;
                }
            }
            bank.count[ch] += band->enabled;
        }
    }
    return xQueueOverwrite(pending, &bank) == pdPASS;
}

void audio_dsp_set_rate(uint32_t rate)
{
    for (size_t i = 0; i < DSP_RATES; i++) {
        if (rates[i] == rate) {
            rate_index = i;
            atomic_store(&sample_rate, rate);
            break;
        }
    }
    memset(active.state, 0, sizeof(active.state));
    fade_left = 0;
    atomic_store(&active_revision, active.bank.revision);
}

uint32_t audio_dsp_active_revision(void) { return atomic_load(&active_revision); }
uint32_t audio_dsp_sample_rate(void) { return atomic_load(&sample_rate); }

static void filter(chain_t *chain, size_t ch, size_t frames, float *output)
{
    if (chain->bank.bypass) {
        memcpy(output, original, frames * sizeof(float));
        return;
    }
    for (size_t i = 0; i < frames; i++) {
        work_a[i] = original[i] * chain->bank.gain;
    }
    float *input = work_a, *next = work_b;
    for (size_t band = 0; band < chain->bank.count[ch]; band++) {
        dsps_biquad_f32(input, next, frames, chain->bank.coef[rate_index][ch][band],
                        chain->state[ch][band]);
        float *swap = input;
        input = next;
        next = swap;
    }
    memcpy(output, input, frames * sizeof(float));
}

static float pcm_sample(const uint8_t *src, uint8_t bits)
{
    if (bits == 16) {
        int16_t value;
        memcpy(&value, src, sizeof(value));
        return value / 32768.0f;
    }
    int32_t value;
    memcpy(&value, src, sizeof(value));
    return value / 2147483648.0f;
}

static void put_sample(uint8_t *dst, uint8_t bits, float value)
{
    if (!isfinite(value)) {
        value = 0;
    }
    const int32_t maximum = bits == 16 ? INT16_MAX : bits == 24 ? 8388607 : INT32_MAX;
    const float scale = bits == 16 ? 32768.0f : bits == 24 ? 8388608.0f : 2147483648.0f;
    int32_t sample = value >= 1.0f ? maximum :
                     value <= -1.0f ? -maximum - 1 : (int32_t)lrintf(value * scale);
    if (sample > maximum) {
        sample = maximum;
    }
    if (bits == 16) {
        const int16_t packed = sample;
        memcpy(dst, &packed, sizeof(packed));
    } else {
        const int32_t packed = bits == 24 ? sample * 256 : sample;
        memcpy(dst, &packed, sizeof(packed));
    }
}

void audio_dsp_process(uint8_t *pcm, size_t frames, uint8_t bits)
{
    if (frames == 0 || frames > DSP_BLOCK_FRAMES) {
        return;
    }
    const size_t fade_frames = rates[rate_index] / 100;
    if (!fade_left && uxQueueMessagesWaiting(pending)) {
        // Receive directly into the spare structure. Avoid copying a bank onto the task stack.
        previous = active;
        if (xQueueReceive(pending, &active.bank, 0) == pdPASS) {
            memset(active.state, 0, sizeof(active.state));
            if (!previous.bank.bypass || !active.bank.bypass) {
                fade_left = fade_frames;
            } else {
                atomic_store(&active_revision, active.bank.revision);
            }
        }
    }
    if (active.bank.bypass && !fade_left) {
        return;
    }

    const size_t bytes = bits == 16 ? 2 : 4;
    for (size_t ch = 0; ch < DSP_CHANNELS; ch++) {
        for (size_t i = 0; i < frames; i++) {
            original[i] = pcm_sample(pcm + (i * DSP_CHANNELS + ch) * bytes, bits);
        }
        filter(&active, ch, frames, current_samples);
        if (fade_left) {
            filter(&previous, ch, frames, old_samples);
        }
        for (size_t i = 0; i < frames; i++) {
            float sample = current_samples[i];
            if (i < fade_left) {
                const float mix = (float)(fade_frames - fade_left + i + 1) / fade_frames;
                sample = old_samples[i] + (sample - old_samples[i]) * mix;
            }
            put_sample(pcm + (i * DSP_CHANNELS + ch) * bytes, bits, sample);
        }
    }
    fade_left = fade_left > frames ? fade_left - frames : 0;
    if (!fade_left) {
        atomic_store(&active_revision, active.bank.revision);
    }
}
