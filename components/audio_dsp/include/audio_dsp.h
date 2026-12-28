#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"
#include "iir_design.h"

enum { DSP_BANDS = 15, DSP_BLOCK_FRAMES = 96, DSP_CHANNELS = 2 };
typedef struct {
    dsp_type_t type;
    double hz, q, db;
    uint32_t order, design_rate;
    double coefficients[5];
    bool enabled;
} dsp_band_t;
typedef struct {
    bool enabled;
    double threshold_db, ratio, attack_ms, release_ms, makeup_db;
} dsp_compressor_t;

typedef struct {
    bool bypass;
    double preamp_db;
    dsp_compressor_t compressor;
    bool invert[DSP_CHANNELS];
    size_t count[DSP_CHANNELS];
    dsp_band_t bands[DSP_CHANNELS][DSP_BANDS];
} dsp_profile_t;

esp_err_t audio_dsp_init(void);
// Called by the profile task. Returns false if any filter cannot be prepared.
bool audio_dsp_prepare(const dsp_profile_t *profile, uint32_t revision);
// The following two functions are called only by the playback task.
void audio_dsp_set_rate(uint32_t sample_rate);
// Master gain is applied before EQ and compression, including during profile fades.
void audio_dsp_process(uint8_t *pcm, size_t frames, uint8_t bits, int32_t gain_q30);
uint32_t audio_dsp_active_revision(void);
uint32_t audio_dsp_sample_rate(void);
uint32_t audio_dsp_required_rate(void);
int32_t audio_dsp_gain_reduction_centidb(void);
