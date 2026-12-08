#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"

enum { DSP_BANDS = 15, DSP_BLOCK_FRAMES = 96, DSP_CHANNELS = 2, DSP_RATES = 4 };
typedef enum { DSP_PEAK, DSP_LOW_SHELF, DSP_HIGH_SHELF, DSP_LOW_PASS, DSP_HIGH_PASS } dsp_type_t;
typedef struct {
    dsp_type_t type;
    double hz, q, db;
    bool enabled;
} dsp_band_t;
typedef struct {
    bool bypass;
    double preamp_db;
    size_t count[DSP_CHANNELS];
    dsp_band_t bands[DSP_CHANNELS][DSP_BANDS];
} dsp_profile_t;

esp_err_t audio_dsp_init(void);
// Called by the profile task. Returns false if any filter cannot be prepared.
bool audio_dsp_prepare(const dsp_profile_t *profile, uint32_t revision);
// The following two functions are called only by the playback task.
void audio_dsp_set_rate(uint32_t sample_rate);
void audio_dsp_process(uint8_t *pcm, size_t frames, uint8_t bits);
uint32_t audio_dsp_active_revision(void);
uint32_t audio_dsp_sample_rate(void);
