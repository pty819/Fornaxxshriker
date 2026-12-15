#pragma once
#include <assert.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <stdio.h>

typedef int gpio_num_t;
typedef int portMUX_TYPE;
typedef int i2c_master_bus_handle_t;
typedef int i2c_master_dev_handle_t;
typedef struct {
    int i2c_port, scl_io_num, sda_io_num, clk_source, glitch_ignore_cnt;
} i2c_master_bus_config_t;
typedef struct {
    int dev_addr_length, device_address, scl_speed_hz;
} i2c_device_config_t;
enum {
    GPIO_NUM_8=8, GPIO_NUM_9, GPIO_NUM_10, GPIO_NUM_11, GPIO_NUM_12,
    GPIO_NUM_13, GPIO_NUM_14, GPIO_NUM_15, GPIO_NUM_32=32, GPIO_NUM_33,
    GPIO_MODE_INPUT, GPIO_MODE_OUTPUT, GPIO_PULLDOWN_ONLY, GPIO_PULLUP_ONLY,
    I2C_NUM_0, I2C_ADDR_BIT_LEN_7, I2C_CLK_SRC_DEFAULT, ESP_ERR_NO_MEM,
    ESP_OK=0, pdPASS=1, portMUX_INITIALIZER_UNLOCKED=0
};
#define ESP_ERROR_CHECK(x) assert((x) == ESP_OK)
#define ESP_LOGE(tag, ...) mock_log(tag, __VA_ARGS__)
#define ESP_LOGW(tag, ...) mock_log(tag, __VA_ARGS__)
#define portENTER_CRITICAL(x) ((void)(x))
#define portEXIT_CRITICAL(x) ((void)(x))
#define pdMS_TO_TICKS(ms) (ms)
void mock_log(const char *, const char *, ...);
int gpio_set_level(int, int);
int gpio_get_level(int);
int gpio_set_direction(int, int);
int gpio_set_pull_mode(int, int);
int64_t esp_timer_get_time(void);
void vTaskDelay(uint32_t);
void vTaskDelete(void *);
int xTaskCreate(void (*)(void *), const char *, int, void *, int, void *);
int i2c_new_master_bus(const i2c_master_bus_config_t *, int *);
int i2c_master_bus_add_device(int, const i2c_device_config_t *, int *);
int i2c_master_transmit(int, const uint8_t *, size_t, int);
int i2c_master_transmit_receive(int, const uint8_t *, size_t, uint8_t *, size_t, int);
#ifdef ACM8816_R42
// Deliberately unavailable in the R4.3 build.
int i2c_master_probe(int, int, int);
#endif
