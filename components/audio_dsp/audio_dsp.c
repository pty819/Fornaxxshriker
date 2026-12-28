#include "audio_dsp.h"
#include "pcm_volume.h"

#include <math.h>
#include <stdatomic.h>
#include <string.h>
#include "dsps_biquad.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"

typedef struct {
    bool enabled;
    float threshold, exponent, makeup;
    float attack[DSP_RATES], release[DSP_RATES];
} compressor_t;

typedef struct {
    uint32_t revision, required_rate;
    bool bypass;
    float gain;
    compressor_t compressor;
    bool invert[DSP_CHANNELS];
    size_t count[DSP_CHANNELS];
    float coef[DSP_RATES][DSP_CHANNELS][DSP_MAX_SECTIONS][5];
} bank_t;
typedef struct {
    bank_t bank;
    float state[DSP_CHANNELS][DSP_MAX_SECTIONS][2];
    float compression_gain;
} chain_t;

static QueueHandle_t pending;
static chain_t active, previous;
static size_t rate_index = 1, fade_left;
// Work spaces are owned by the playback task.
static float original[DSP_BLOCK_FRAMES];
// The P4 biquad kernel preloads the next input at the end of each iteration.
static float work_a[DSP_BLOCK_FRAMES + 1], work_b[DSP_BLOCK_FRAMES + 1];
static float current_samples[DSP_CHANNELS][DSP_BLOCK_FRAMES];
static float old_samples[DSP_CHANNELS][DSP_BLOCK_FRAMES];
static atomic_uint active_revision, required_rate, sample_rate = 48000;
static atomic_int gain_reduction_centidb;


esp_err_t audio_dsp_init(void)
{
    pending = xQueueCreate(1, sizeof(bank_t));
    active.bank.bypass = true;
    return pending ? ESP_OK : ESP_ERR_NO_MEM;
}

static bool in_range(double value, double minimum, double maximum)
{
    return isfinite(value) && value >= minimum && value <= maximum;
}

static bool setup_compressor(compressor_t *dst, const dsp_compressor_t *src)
{
    if (!src->enabled) {
        return true;
    }
    if (!in_range(src->threshold_db, -60, 0) || !in_range(src->ratio, 1, 20) ||
            !in_range(src->attack_ms, 0.1, 100) || !in_range(src->release_ms, 10, 1000) ||
            !in_range(src->makeup_db, 0, 24)) {
        return false;
    }
    dst->enabled = true;
    dst->threshold = pow(10, src->threshold_db / 20);
    dst->exponent = 1 / src->ratio - 1;
    dst->makeup = pow(10, src->makeup_db / 20);
    for (size_t rate = 0; rate < DSP_RATES; rate++) {
        dst->attack[rate] = -expm1(-1000 / (src->attack_ms * dsp_sample_rates[rate]));
        dst->release[rate] = -expm1(-1000 / (src->release_ms * dsp_sample_rates[rate]));
    }
    return true;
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
    memcpy(bank.invert, profile->invert, sizeof(bank.invert));
    if (!setup_compressor(&bank.compressor, &profile->compressor)) {
        return false;
    }
    for (size_t ch = 0; ch < DSP_CHANNELS; ch++) {
        if (profile->count[ch] > DSP_BANDS) {
            return false;
        }
        for (size_t i = 0; i < profile->count[ch]; i++) {
            const dsp_band_t *band = &profile->bands[ch][i];
            const bool raw = band->type == DSP_RAW;
            if (raw && band->enabled) {
                if (bank.required_rate && bank.required_rate != band->design_rate) {
                    return false;
                }
                bank.required_rate = band->design_rate;
            }
            int sections;
            for (size_t r = 0; r < DSP_RATES; r++) {
                float out[DSP_MAX_TEMPLATE_SECTIONS][5];
                const uint32_t rate = raw ? band->design_rate : dsp_sample_rates[r];
                sections = dsp_design_iir(band->type, band->hz, band->q, band->db,
                                          band->order, rate, band->coefficients, out);
                if (!sections) {
                    return false;
                }
                if (band->enabled) {
                    if (bank.count[ch] + sections > DSP_MAX_SECTIONS) {
                        return false;
                    }
                    memcpy(bank.coef[r][ch] + bank.count[ch], out, sections * sizeof(out[0]));
                }
            }
            if (band->enabled) {
                bank.count[ch] += sections;
            }
        }
    }
    return xQueueOverwrite(pending, &bank) == pdPASS;
}

static void publish_active(void)
{
    atomic_store(&required_rate, active.bank.bypass ? 0 : active.bank.required_rate);
    atomic_store(&active_revision, active.bank.revision);
}

void audio_dsp_set_rate(uint32_t rate)
{
    for (size_t i = 0; i < DSP_RATES; i++) {
        if (dsp_sample_rates[i] == rate) {
            rate_index = i;
            atomic_store(&sample_rate, rate);
            break;
        }
    }
    memset(active.state, 0, sizeof(active.state));
    active.compression_gain = 1;
    atomic_store(&gain_reduction_centidb, 0);
    fade_left = 0;
    publish_active();
}

uint32_t audio_dsp_active_revision(void) { return atomic_load(&active_revision); }
uint32_t audio_dsp_sample_rate(void) { return atomic_load(&sample_rate); }
uint32_t audio_dsp_required_rate(void) { return atomic_load(&required_rate); }
int32_t audio_dsp_gain_reduction_centidb(void) { return atomic_load(&gain_reduction_centidb); }

static bool muted_by_rate(const chain_t *chain)
{
    return chain->bank.required_rate && chain->bank.required_rate != dsp_sample_rates[rate_index];
}

static void filter(chain_t *chain, size_t ch, size_t frames, float *output)
{
    if (chain->bank.bypass) {
        memcpy(output, original, frames * sizeof(float));
        return;
    }
    if (muted_by_rate(chain)) {
        memset(output, 0, frames * sizeof(float));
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

static void dynamics(chain_t *chain, size_t frames, float output[][DSP_BLOCK_FRAMES])
{
    if (chain->bank.bypass || muted_by_rate(chain)) {
        return;
    }
    const compressor_t *comp = &chain->bank.compressor;
    if (comp->enabled) {
        const float minimum = 0.00001f; // Bound the meter and avoid log(0).
        for (size_t i = 0; i < frames; i++) {
            // One linked detector keeps both channels on the same gain trajectory.
            const float peak = fmaxf(fabsf(output[0][i]), fabsf(output[1][i]));
            const float target = peak > comp->threshold ?
                                 fmaxf(minimum, powf(peak / comp->threshold, comp->exponent)) : 1;
            const float blend = target < chain->compression_gain ?
                                comp->attack[rate_index] : comp->release[rate_index];
            chain->compression_gain += blend * (target - chain->compression_gain);
            const float gain = chain->compression_gain * comp->makeup;
            output[0][i] *= gain;
            output[1][i] *= gain;
        }
    }
    for (size_t ch = 0; ch < DSP_CHANNELS; ch++) {
        if (chain->bank.invert[ch]) {
            for (size_t i = 0; i < frames; i++) {
                output[ch][i] = -output[ch][i];
            }
        }
    }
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

void audio_dsp_process(uint8_t *pcm, size_t frames, uint8_t bits, int32_t gain_q30)
{
    if (frames == 0 || frames > DSP_BLOCK_FRAMES) {
        return;
    }
    const size_t fade_frames = dsp_sample_rates[rate_index] / 100;
    if (!fade_left && uxQueueMessagesWaiting(pending)) {
        // Receive directly into the spare structure. Avoid copying a bank onto the task stack.
        previous = active;
        if (xQueueReceive(pending, &active.bank, 0) == pdPASS) {
            memset(active.state, 0, sizeof(active.state));
            active.compression_gain = previous.bank.compressor.enabled && !previous.bank.bypass ?
                                      previous.compression_gain : 1;
            if (!previous.bank.bypass || !active.bank.bypass) {
                fade_left = fade_frames;
            } else {
                publish_active();
            }
        }
    }
    const size_t bytes = bits == 16 ? 2 : 4;
    if (active.bank.bypass && !fade_left) {
        // Preserve the integer path for bypass, including all 32 bits at unity.
        pcm_apply_gain(pcm, frames * DSP_CHANNELS * bytes, bits, gain_q30);
        atomic_store(&gain_reduction_centidb, 0);
        return;
    }

    // Scale once in float before either bank, without rounding back to PCM.
    const float gain = (float)gain_q30 / PCM_GAIN_UNITY;
    for (size_t ch = 0; ch < DSP_CHANNELS; ch++) {
        for (size_t i = 0; i < frames; i++) {
            original[i] = gain * pcm_sample(pcm + (i * DSP_CHANNELS + ch) * bytes, bits);
        }
        filter(&active, ch, frames, current_samples[ch]);
        if (fade_left) {
            filter(&previous, ch, frames, old_samples[ch]);
        }
    }
    dynamics(&active, frames, current_samples);
    if (fade_left) {
        dynamics(&previous, frames, old_samples);
    }
    int32_t reduction = 0;
    if (active.bank.compressor.enabled && !active.bank.bypass && !muted_by_rate(&active)) {
        reduction = lrintf(-2000 * log10f(active.compression_gain));
    }
    atomic_store(&gain_reduction_centidb, reduction);
    for (size_t ch = 0; ch < DSP_CHANNELS; ch++) {
        for (size_t i = 0; i < frames; i++) {
            float sample = current_samples[ch][i];
            if (i < fade_left) {
                const float mix = (float)(fade_frames - fade_left + i + 1) / fade_frames;
                sample = old_samples[ch][i] + (sample - old_samples[ch][i]) * mix;
            }
            // Future per-channel DPD belongs here, after the fade and before clipping.
            put_sample(pcm + (i * DSP_CHANNELS + ch) * bytes, bits, sample);
        }
    }
    fade_left = fade_left > frames ? fade_left - frames : 0;
    if (!fade_left) {
        publish_active();
    }
}
