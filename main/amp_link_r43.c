// R4.3 (scheme B) only. J9 pins 17 and 18 are feedback, never drive them.
#include "amp_link.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

enum {
    MUTE = GPIO_NUM_8,
    PDN_N = GPIO_NUM_9,
    ESP_PGOOD = GPIO_NUM_12,
    LINK_OE_N = GPIO_NUM_13,
    LINK_TIMEOUT_US = 1000000,
    SETTLE_US = 10000,
};

static int last_pgood;
static int last_oe_n;
static bool link_lost;

void amp_link_mute(bool inhibit)
{
    ESP_ERROR_CHECK(gpio_set_level(MUTE, inhibit));
}

void amp_link_shutdown(void)
{
    amp_link_mute(true);
    ESP_ERROR_CHECK(gpio_set_level(PDN_N, 0));
}

void amp_link_init(void)
{
    // Preload the outputs before driving them. Bias open feedback inputs to
    // "not ready"; the board already has R40 and R42 on the same nets.
    amp_link_shutdown();
    ESP_ERROR_CHECK(gpio_set_direction(MUTE, GPIO_MODE_OUTPUT));
    ESP_ERROR_CHECK(gpio_set_direction(PDN_N, GPIO_MODE_OUTPUT));
    ESP_ERROR_CHECK(gpio_set_direction(ESP_PGOOD, GPIO_MODE_INPUT));
    ESP_ERROR_CHECK(gpio_set_direction(LINK_OE_N, GPIO_MODE_INPUT));
    ESP_ERROR_CHECK(gpio_set_pull_mode(ESP_PGOOD, GPIO_PULLDOWN_ONLY));
    ESP_ERROR_CHECK(gpio_set_pull_mode(LINK_OE_N, GPIO_PULLUP_ONLY));
}

static bool sample_ready(void)
{
    last_pgood = gpio_get_level(ESP_PGOOD);
    last_oe_n = gpio_get_level(LINK_OE_N);
    return last_pgood && !last_oe_n;
}

bool amp_link_enabled(void)
{
    // Do not retry a partially programmed pair if a rail flickers. Keep the
    // failing sample for the diagnostic, even if power returns before logging.
    if (!link_lost && !sample_ready()) {
        link_lost = true;
    }
    return !link_lost;
}

bool amp_link_start(i2c_master_bus_handle_t bus)
{
    (void)bus;
    // U3 propagates the requested PDN release only after U8 enables it.
    // Measure from the first valid sample, not from ESP power-up.
    amp_link_mute(true);
    ESP_ERROR_CHECK(gpio_set_level(PDN_N, 1));
    const int64_t start = esp_timer_get_time();
    int64_t ready_since = -1;
    for (;;) {
        const bool ready = sample_ready();
        const int64_t now = esp_timer_get_time();
        if (now - start >= LINK_TIMEOUT_US) {
            amp_link_shutdown();
            return false;
        }
        if (!ready) {
            ready_since = -1;
        } else if (ready_since < 0) {
            ready_since = now;
        } else if (now - ready_since >= SETTLE_US) {
            return true;
        }
        vTaskDelay(1);
    }
}

void amp_link_log_failure(void)
{
    const char *reason = !last_pgood ? "ESP 3V3 / U6 not ready" :
                        last_oe_n ? "ESP ready; check AMP 3V3, U7/U8 or J9" :
                        "link not stable for 10 ms";
    ESP_LOGE("acm8816-r43", "%s (ESP_PGOOD=%d LINK_OE_N=%d)", reason, last_pgood, last_oe_n);
}
