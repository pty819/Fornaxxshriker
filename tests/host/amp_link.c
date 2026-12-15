#include "amp_idf_mock.h"
#include "amp_r42.h"
#include <stdarg.h>
#include <string.h>

static int direction[16], level[16], probes, transactions, first_io, releases, deletes;
static uint8_t registers[2][256];
static char logs[1024];
static const char *scenario;
static int ms;
static bool is(const char *name) { return strcmp(name, scenario) == 0; }

void mock_log(const char *tag, const char *fmt, ...)
{
    va_list args;
    va_start(args, fmt);
    vsnprintf(logs + strlen(logs), sizeof(logs) - strlen(logs), fmt, args);
    va_end(args);
}

int64_t esp_timer_get_time(void) { return ms * 1000LL; }
int gpio_set_level(int pin, int value)
{
#ifdef ACM8816_R43
    assert(pin == 8 || pin == 9);
#else
    assert(pin == 8 || pin == 9 || pin == 12 || pin == 13);
#endif
    if (pin == 8 && !value) {
        assert(level[9] && registers[0][4] == 3 && registers[1][4] == 3);
        ++releases;
    }
    level[pin] = value;
    return ESP_OK;
}
int gpio_set_direction(int pin, int mode)
{
#ifdef ACM8816_R43
    if (pin == 12 || pin == 13) assert(mode == GPIO_MODE_INPUT);
#endif
    direction[pin] = mode;
    return ESP_OK;
}
int gpio_set_pull_mode(int pin, int mode)
{
    assert(direction[pin] == GPIO_MODE_INPUT);
    return ESP_OK;
}
int gpio_get_level(int pin)
{
    assert(direction[pin] == GPIO_MODE_INPUT);
    if (pin == 12) return !is("missing-esp") && (is("already-ready") || ms >= 140);
    if (pin == 13) {
        if (is("already-ready")) return 0;
        if (is("timeout") || is("missing-esp") || ms < 320) return 1;
        if (is("unstable")) return ms < 996;
        if (is("bounce")) return ms >= 326 && ms < 350;
        return is("drop") && releases;
    }
    return !(pin == 15 && is("fault") && releases);
}

void vTaskDelay(uint32_t ticks)
{
    ms += ticks;
    assert(ms < 1300);
    if (is("normal") || is("bounce") || is("fault") || is("drop") || is("already-ready")) {
        amp_r42_frame();
        if (releases && !is("drop") && !is("fault")) registers[0][0x17] = 1;
    }
}
void vTaskDelete(void *arg) { ++deletes; }

int xTaskCreate(void (*fn)(void *), const char *name, int stack, void *arg, int priority, void *task)
{
    assert(direction[8] == GPIO_MODE_OUTPUT && direction[9] == GPIO_MODE_OUTPUT);
    assert(level[8] && !level[9]);
    for (int i=10; i<=15; ++i) {
#ifdef ACM8816_R42
        if (i == 12 || i == 13) {
            assert(direction[i] == GPIO_MODE_OUTPUT && level[i] == (i == 12));
            continue;
        }
#endif
        assert(direction[i] == GPIO_MODE_INPUT);
    }
    fn(arg);
    return pdPASS;
}
int i2c_new_master_bus(const i2c_master_bus_config_t *config, int *bus)
{
    assert(config->scl_io_num == 32 && config->sda_io_num == 33);
    *bus = 1;
    return ESP_OK;
}
int i2c_master_bus_add_device(int bus, const i2c_device_config_t *cfg, int *chip)
{
    *chip = cfg->device_address - 0x40;
    assert(*chip == 0 || *chip == 1);
    return ESP_OK;
}
#ifdef ACM8816_R42
int i2c_master_probe(int bus, int addr, int timeout)
{
    ++probes;
    assert(level[8] && level[12] && level[9] && level[13]);
    return !is("timeout") && ms >= (addr == 0x40 ? 140 : 320) ? ESP_OK : -1;
}
#endif
int i2c_master_transmit(int chip, const uint8_t *data, size_t len, int timeout)
{
    assert(len == 2 && level[9]);
    if (!transactions++) first_io = ms;
    if (is("nack")) return -1;
    registers[chip][data[0]] = data[1];
    return ESP_OK;
}
int i2c_master_transmit_receive(int chip, const uint8_t *reg, size_t count, uint8_t *out,
                                size_t len, int timeout)
{
    assert(count == 1 && len == 1 && level[9]);
    ++transactions;
    *out = registers[chip][*reg];
    return ESP_OK;
}
int main(int argc, char **argv)
{
    assert(argc == 2);
    scenario = argv[1];
    registers[0][0x15] = registers[1][0x15] = 0x16;
    amp_r42_format(48000, 16);
    amp_r42_init();
    assert(deletes == 1 && level[8] && !level[9]);
#ifdef ACM8816_R43
    assert(!probes);
    if (is("missing-esp")) assert(strstr(logs, "U6"));
    if (is("timeout")) assert(strstr(logs, "U7/U8"));
    if (is("unstable")) assert(strstr(logs, "not stable"));
    if (is("drop")) assert(strstr(logs, "link lost"));
    if (transactions) assert(first_io == (is("bounce") ? 360 : is("already-ready") ? 10 : 330));
#else
    assert(probes && level[12] && !level[13]);
    if (transactions) assert(first_io >= 330);
#endif
    if (is("timeout") || is("missing-esp") || is("unstable")) {
        assert(ms >= 1000 && !transactions && !releases);
    } else if (is("nack")) {
        assert(transactions == 1 && !releases);
    } else {
        assert(transactions > 1 && releases == 1);
    }
    printf("PASS %-14s probes=%d first_io_ms=%d latched_off=1\n", scenario, probes, first_io);
}
