/*
 * Based on the ESP-IDF I2S USB example.
 * SPDX-FileCopyrightText: 2025 Espressif Systems (Shanghai) CO LTD
 * SPDX-License-Identifier: CC0-1.0
 */

#include <stdatomic.h>
#include <stdint.h>
#include <string.h>

#include "audio_dsp.h"
#include "amp_r42.h"
#include "profile_usb.h"
#include "driver/gpio.h"
#include "driver/i2s_std.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "hal/usb_wrap_ll.h"
#include "sdkconfig.h"
#include "usb_device_uac.h"

static const char *TAG = "usb2iis";
enum { DMA_FRAMES = 96, DMA_BUFFERS = 6 };
// ACM8816 datasheet V1.1 §9.3.4 specifies at least 10 ms without LRCLK.
enum { ACM8816_LRCLK_HALT_MS = 10 };
static i2s_chan_handle_t tx;
static bool tx_enabled;
static uint8_t playback_bits = 16;
static const uint8_t silent_dma[DMA_FRAMES * (DMA_BUFFERS + 1) * 8];
static atomic_bool muted;
static atomic_int volume_percent = 100;

static void i2s_driver_init(void)
{
    i2s_chan_config_t channel = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_AUTO, I2S_ROLE_MASTER);
    channel.auto_clear = true;
    channel.dma_desc_num = DMA_BUFFERS;
    channel.dma_frame_num = DMA_FRAMES;
    ESP_ERROR_CHECK(i2s_new_channel(&channel, &tx, NULL));

    const i2s_std_config_t audio = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(CONFIG_UAC_SAMPLE_RATE),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT,
                                                       I2S_SLOT_MODE_STEREO),
        .gpio_cfg = {
            .mclk = GPIO_NUM_19,
            .bclk = GPIO_NUM_16,
            .ws = GPIO_NUM_17,
            .dout = GPIO_NUM_18,
            .din = I2S_GPIO_UNUSED,
        },
    };
    ESP_ERROR_CHECK(i2s_channel_init_std_mode(tx, &audio));
    ESP_ERROR_CHECK(i2s_channel_enable(tx));
    tx_enabled = true;
}

static esp_err_t stop_playback_for_format_change(void)
{
    amp_r42_hold();
    // Drain the old PCM with one DMA ring of silence plus one descriptor that can play.
    const size_t frame_bytes = playback_bits == 16 ? 4 : 8;
    const size_t silence_bytes = DMA_FRAMES * (DMA_BUFFERS + 1) * frame_bytes;
    size_t written = 0;
    const esp_err_t write_err = i2s_channel_write(tx, silent_dma, silence_bytes, &written, 20);

    const esp_err_t stop_err = i2s_channel_disable(tx);
    if (stop_err != ESP_OK) {
        return stop_err;
    }
    tx_enabled = false;

    // Start counting only after the driver stops TX. Tick alignment must not shorten the halt.
    const int64_t stopped_at = esp_timer_get_time();
    vTaskDelay(pdMS_TO_TICKS(ACM8816_LRCLK_HALT_MS) + 1);
    while (esp_timer_get_time() - stopped_at < ACM8816_LRCLK_HALT_MS * 1000) {
        vTaskDelay(1);
    }

    if (write_err != ESP_OK) {
        return write_err;
    }
    return written == silence_bytes ? ESP_OK : ESP_ERR_INVALID_SIZE;
}

static esp_err_t reset_playback_format(uint32_t rate, uint8_t bits, void *arg)
{
    if (tx_enabled) {
        const esp_err_t err = stop_playback_for_format_change();
        if (err != ESP_OK) {
            return err;
        }
    }

    // 24-bit UAC samples are left-aligned in their 32-bit USB and I2S slots.
    const i2s_data_bit_width_t width = bits == 16 ? I2S_DATA_BIT_WIDTH_16BIT
                                                 : I2S_DATA_BIT_WIDTH_32BIT;
    const i2s_std_slot_config_t slots =
        I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(width, I2S_SLOT_MODE_STEREO);
    const i2s_std_clk_config_t clocks = I2S_STD_CLK_DEFAULT_CONFIG(rate);
    esp_err_t err = i2s_channel_reconfig_std_slot(tx, &slots);
    if (err != ESP_OK) {
        return err;
    }
    err = i2s_channel_reconfig_std_clock(tx, &clocks);
    if (err != ESP_OK) {
        return err;
    }
    const size_t dma_bytes = DMA_FRAMES * DMA_BUFFERS * (bits == 16 ? 4 : 8);
    size_t loaded = 0;
    err = i2s_channel_preload_data(tx, silent_dma, dma_bytes, &loaded);
    if (err != ESP_OK || loaded != dma_bytes) {
        return err == ESP_OK ? ESP_ERR_INVALID_SIZE : err;
    }
    err = i2s_channel_enable(tx);
    if (err != ESP_OK) {
        return err;
    }

    tx_enabled = true;
    playback_bits = bits;
    amp_r42_format(rate, bits);
    audio_dsp_set_rate(rate);
    ESP_LOGI(TAG, "I2S format: %lu Hz / %u-bit (%u-bit slots)",
             (unsigned long)rate, bits, width);
    return ESP_OK;
}

static esp_err_t usb_uac_device_output_cb(uint8_t *buf, size_t len, void *arg)
{
    const size_t sample_bytes = playback_bits == 16 ? 2 : 4;
    if (len % (2 * sample_bytes) != 0) {
        return ESP_ERR_INVALID_SIZE;
    }

    audio_dsp_process(buf, len / (2 * sample_bytes), playback_bits);

    const int gain = atomic_load_explicit(&volume_percent, memory_order_relaxed);
    if (atomic_load_explicit(&muted, memory_order_relaxed)) {
        memset(buf, 0, len);
    } else if (gain != 100 && sample_bytes == 2) {
        for (size_t offset = 0; offset < len; offset += sizeof(int16_t)) {
            int16_t sample;
            memcpy(&sample, buf + offset, sizeof(sample));
            sample = (int16_t)((int32_t)sample * gain / 100);
            memcpy(buf + offset, &sample, sizeof(sample));
        }
    } else if (gain != 100) {
        for (size_t offset = 0; offset < len; offset += sizeof(int32_t)) {
            int32_t sample;
            memcpy(&sample, buf + offset, sizeof(sample));
            sample = (int32_t)((int64_t)sample * gain / 100);
            if (playback_bits == 24) {
                sample &= ~0xff;
            }
            memcpy(buf + offset, &sample, sizeof(sample));
        }
    }

    size_t written;
    esp_err_t result = i2s_channel_write(tx, buf, len, &written, 20);
    if (result == ESP_OK && written != len) {
        result = ESP_ERR_INVALID_SIZE;
    }
    if (result == ESP_OK && written == len && written != 0) {
        if (!atomic_load_explicit(&muted, memory_order_relaxed)) {
            amp_r42_frame();
        }
    } else {
        amp_r42_hold();
        ESP_LOGW(TAG, "Incomplete PCM write: %s", esp_err_to_name(result));
        return result;
    }

    return ESP_OK;
}

static void usb_uac_device_set_mute_cb(uint32_t mute, void *arg)
{
    atomic_store_explicit(&muted, mute != 0, memory_order_relaxed);
    if (mute) {
        amp_r42_hold();
    }
}

static void usb_uac_device_set_volume_cb(uint32_t volume, void *arg)
{
    atomic_store_explicit(&volume_percent, volume <= 100 ? (int)volume : 100,
                          memory_order_relaxed);
}

void app_main(void)
{
    ESP_ERROR_CHECK(audio_dsp_init());
    profile_usb_restore();
    i2s_driver_init();
    amp_r42_format(CONFIG_UAC_SAMPLE_RATE, 16);
    amp_r42_init();

    // The board's USB-C data port is wired to FSLS PHY 0 (GPIO24/25).
    usb_wrap_ll_phy_select(&USB_WRAP, 0);
    ESP_ERROR_CHECK(gpio_set_drive_capability(GPIO_NUM_24, GPIO_DRIVE_CAP_3));
    ESP_ERROR_CHECK(gpio_set_drive_capability(GPIO_NUM_25, GPIO_DRIVE_CAP_3));

    uac_device_config_t config = {
        .output_cb = usb_uac_device_output_cb,
        .set_playback_format_cb = reset_playback_format,
        .set_mute_cb = usb_uac_device_set_mute_cb,
        .set_volume_cb = usb_uac_device_set_volume_cb,
    };
    ESP_ERROR_CHECK(uac_device_init(&config));
    ESP_ERROR_CHECK(profile_usb_start());
    ESP_LOGI(TAG, "Ready: USB FS asynchronous playback -> I2S");
}
