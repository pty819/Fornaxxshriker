// R4.2 J9 only. V1.1 MUTE is high true. All bus access belongs to one task.
#include <stdatomic.h>
#include "amp_r42.h"
#include "acm8816.h"
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "profiles.h"

static const char *TAG = "acm8816-r42";
static const gpio_num_t mute_pins[] = {GPIO_NUM_8, GPIO_NUM_12};
static const gpio_num_t pdn_pins[] = {GPIO_NUM_9, GPIO_NUM_13};
static const gpio_num_t warn_pins[] = {GPIO_NUM_10, GPIO_NUM_14};
static const gpio_num_t fault_pins[] = {GPIO_NUM_11, GPIO_NUM_15};
static i2c_master_dev_handle_t chips[2];
static i2c_master_bus_handle_t bus;
static atomic_uint last_pcm_ms;
static atomic_uint generation;
static atomic_uint stream_format;
static atomic_bool receiving;
static acm8816_pair_t pair;
static portMUX_TYPE mute_lock = portMUX_INITIALIZER_UNLOCKED;

static uint32_t now_ms(void)
{
    return (uint32_t)(esp_timer_get_time() / 1000);
}

static bool audio_present(void)
{
    return atomic_load(&receiving) && now_ms() - atomic_load(&last_pcm_ms) < 50;
}

static bool fault_asserted(void)
{
    return !gpio_get_level(fault_pins[0]) || !gpio_get_level(fault_pins[1]);
}

static void mute_both(bool inhibit)
{
    for (int i = 0; i < 2; ++i) {
        ESP_ERROR_CHECK(gpio_set_level(mute_pins[i], inhibit ? 1 : 0));
    }
}

void amp_r42_hold(void)
{
    portENTER_CRITICAL(&mute_lock);
    atomic_store(&receiving, false);
    atomic_fetch_add(&generation, 1);
    mute_both(true);
    portEXIT_CRITICAL(&mute_lock);
}

void amp_r42_format(uint32_t rate, uint8_t bits)
{
    atomic_store(&stream_format, (rate << 8) | bits);
}

void amp_r42_frame(void)
{
    atomic_store(&last_pcm_ms, now_ms());
    atomic_store(&receiving, true);
}

static void inhibit_cb(void *ctx, bool inhibit)
{
    // Only the task releases hardware mute after a final clock and pin check.
    if (inhibit) {
        mute_both(true);
    }
}

static bool reg_write(void *ctx, uint8_t addr, uint8_t reg, uint8_t value)
{
    const uint8_t data[] = {reg, value};
    return addr >= 0x40 && addr <= 0x41 &&
           i2c_master_transmit(chips[addr - 0x40], data, sizeof(data), 20) == ESP_OK;
}

static bool reg_read(void *ctx, uint8_t addr, uint8_t reg, uint8_t *value)
{
    return addr >= 0x40 && addr <= 0x41 &&
           i2c_master_transmit_receive(chips[addr - 0x40], &reg, 1, value, 1, 20) == ESP_OK;
}

static void delay_ms(void *ctx, uint32_t ms)
{
    vTaskDelay(pdMS_TO_TICKS(ms) + 1);
}

// CN809S holds ESP_PGOOD/AMP_PGOOD low for at least 140 ms after each 3.3 V
// rail is valid. U8 gates U3/U4 outputs and the U5 I2C switch until both
// release, so the chip-side PDN_N and I2C link only come up then. Poll for
// both addresses instead of relying on a fixed delay; CN809S gives no maximum.
enum { LINK_READY_TIMEOUT_MS = 1000, LINK_POLL_MS = 10 };

static bool link_ready(void)
{
    return i2c_master_probe(bus, 0x40, 20) == ESP_OK &&
           i2c_master_probe(bus, 0x41, 20) == ESP_OK;
}

static bool wait_for_link(void)
{
    const int64_t start = esp_timer_get_time();
    while (esp_timer_get_time() - start < LINK_READY_TIMEOUT_MS * 1000) {
        if (link_ready()) {
            return true;
        }
        delay_ms(NULL, LINK_POLL_MS);
    }
    return false;
}

static void run_amplifier(void *arg)
{
    const acm8816_io_t io = {.write = reg_write, .read = reg_read, .delay_ms = delay_ms,
                             .set_output_inhibit = inhibit_cb};
    acm8816_fault_report_t reports[2] = {0};
    for (int i = 0; i < 2; ++i) {
        ESP_ERROR_CHECK(gpio_set_level(pdn_pins[i], 1));
    }
    // ACM8816 V1.1 section 9.11 requires 5 ms from PDN release to I2C access.
    // The first probe can succeed as soon as the hardware link opens, which is
    // also when the gated PDN_N reaches the chips.
    acm8816_result_t status = ACM8816_BUS_ERROR;
    if (wait_for_link()) {
        delay_ms(NULL, 10);
        status = acm8816_start_r42_muted(&pair, &io, profiles);
    } else {
        ESP_LOGE(TAG, "Amplifier I2C link not ready after %d ms", LINK_READY_TIMEOUT_MS);
    }
    unsigned seen = atomic_load(&generation);
    bool playing = false;
    int old_warn = 0;
    while (status == ACM8816_OK) {
        unsigned epoch = atomic_load(&generation);
        // A deliberate LRCLK halt can raise CLK_FAULT transiently. Keep
        // hardware mute asserted until frames resume, then recheck both chips.
        if (!audio_present() || seen != epoch) {
            if (playing) {
                status = acm8816_set_muted(&pair, true);
                playing = false;
            }
            seen = epoch;
            vTaskDelay(1);
            continue;
        }
        if (fault_asserted()) {
            status = ACM8816_FAULT_ACTIVE;
            break;
        }
        int warn = (!gpio_get_level(warn_pins[0])) | ((!gpio_get_level(warn_pins[1])) << 1);
        if (warn && warn != old_warn) {
            ESP_LOGW(TAG, "WARN_N asserted, channel mask %d", warn);
        }
        old_warn = warn;
        if (!playing) {
            const unsigned fmt = atomic_load(&stream_format);
            status = acm8816_r42_format(&pair, fmt >> 8, fmt & 0xff);
            if (status != ACM8816_OK) {
                break;
            }
            if (!audio_present() || atomic_load(&generation) != epoch) {
                vTaskDelay(1);
                continue;
            }
            status = acm8816_set_muted(&pair, false);
            if (status != ACM8816_OK) {
                break;
            }
            // Serialize with the format/mute callbacks. Never run I2C in this section.
            portENTER_CRITICAL(&mute_lock);
            playing = audio_present() && !fault_asserted() && atomic_load(&generation) == epoch;
            mute_both(!playing);
            portEXIT_CRITICAL(&mute_lock);
            if (!playing) {
                status = acm8816_set_muted(&pair, true);
            }
        } else {
            status = acm8816_poll_faults(&pair, reports);
        }
        if (status == ACM8816_OK) {
            vTaskDelay(1);
        }
    }
    mute_both(true);
    for (int i = 0; i < 2; ++i) {
        ESP_ERROR_CHECK(gpio_set_level(pdn_pins[i], 0));
    }
    ESP_LOGE(TAG, "Amplifier latched off (%d). Check supply, profiles and faults before reset.", status);
    vTaskDelete(NULL);
}

void amp_r42_init(void)
{
    // Preload output latches before enabling the pins. R44/R46 and R19/R29
    // already hold MUTE high while the ESP or either supply is absent.
    for (int i = 0; i < 2; ++i) {
        ESP_ERROR_CHECK(gpio_set_level(mute_pins[i], 1));
        ESP_ERROR_CHECK(gpio_set_level(pdn_pins[i], 0));
        ESP_ERROR_CHECK(gpio_set_direction(mute_pins[i], GPIO_MODE_OUTPUT));
        ESP_ERROR_CHECK(gpio_set_direction(pdn_pins[i], GPIO_MODE_OUTPUT));
        ESP_ERROR_CHECK(gpio_set_direction(warn_pins[i], GPIO_MODE_INPUT));
        ESP_ERROR_CHECK(gpio_set_direction(fault_pins[i], GPIO_MODE_INPUT));
        ESP_ERROR_CHECK(gpio_set_pull_mode(warn_pins[i], GPIO_PULLUP_ONLY));
        ESP_ERROR_CHECK(gpio_set_pull_mode(fault_pins[i], GPIO_PULLUP_ONLY));
    }
    const i2c_master_bus_config_t bus_cfg = {
        .i2c_port = I2C_NUM_0, .scl_io_num = GPIO_NUM_32, .sda_io_num = GPIO_NUM_33,
        .clk_source = I2C_CLK_SRC_DEFAULT, .glitch_ignore_cnt = 7,
    };
    ESP_ERROR_CHECK(i2c_new_master_bus(&bus_cfg, &bus));
    for (int i = 0; i < 2; ++i) {
        const i2c_device_config_t chip = {.dev_addr_length = I2C_ADDR_BIT_LEN_7,
            .device_address = 0x40 + i, .scl_speed_hz = 100000};
        ESP_ERROR_CHECK(i2c_master_bus_add_device(bus, &chip, &chips[i]));
    }
    ESP_ERROR_CHECK(xTaskCreate(run_amplifier, "amp42", 4096, NULL, 5, NULL) == pdPASS
                    ? ESP_OK : ESP_ERR_NO_MEM);
}
