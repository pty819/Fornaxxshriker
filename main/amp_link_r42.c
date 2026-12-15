// Legacy R4.2 only. Keep the dual-address wait from fc840b2.
#include "amp_link.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const gpio_num_t mute_pins[] = {GPIO_NUM_8, GPIO_NUM_12};
static const gpio_num_t pdn_pins[] = {GPIO_NUM_9, GPIO_NUM_13};

void amp_link_mute(bool inhibit)
{
    for (int i = 0; i < 2; ++i) {
        ESP_ERROR_CHECK(gpio_set_level(mute_pins[i], inhibit));
    }
}

void amp_link_shutdown(void)
{
    amp_link_mute(true);
    for (int i = 0; i < 2; ++i) {
        ESP_ERROR_CHECK(gpio_set_level(pdn_pins[i], 0));
    }
}

void amp_link_init(void)
{
    amp_link_shutdown();
    for (int i = 0; i < 2; ++i) {
        ESP_ERROR_CHECK(gpio_set_direction(mute_pins[i], GPIO_MODE_OUTPUT));
        ESP_ERROR_CHECK(gpio_set_direction(pdn_pins[i], GPIO_MODE_OUTPUT));
    }
}

bool amp_link_enabled(void)
{
    return true;
}

bool amp_link_start(i2c_master_bus_handle_t bus)
{
    for (int i = 0; i < 2; ++i) {
        ESP_ERROR_CHECK(gpio_set_level(pdn_pins[i], 1));
    }
    const int64_t start = esp_timer_get_time();
    while (esp_timer_get_time() - start < 1000000) {
        // CN809S reset release is delayed and not directly observable on R4.2.
        if (i2c_master_probe(bus, 0x40, 20) == ESP_OK &&
                i2c_master_probe(bus, 0x41, 20) == ESP_OK) {
            vTaskDelay(pdMS_TO_TICKS(10) + 1);
            return true;
        }
        vTaskDelay(pdMS_TO_TICKS(10) + 1);
    }
    amp_link_shutdown();
    return false;
}

void amp_link_log_failure(void)
{
    ESP_LOGE("acm8816-r42", "I2C link timeout waiting for 0x40 and 0x41");
}
