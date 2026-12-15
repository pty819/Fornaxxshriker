#include "acm8816.h"
#include "profiles.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

enum { PAGE = 0, STATE = 4, DIE_ID = 0x15, FAULT1 = 0x17, FAULT2 = 0x18 };

typedef struct {
    uint8_t pages[ACM8816_CHANNELS];
    uint8_t registers[ACM8816_CHANNELS][256][256];
    size_t operations;
    size_t fail_at;
    unsigned inhibit_releases;
    unsigned elapsed;
    bool inhibited;
    bool bus_down;
    bool fault_on_right_play;
    uint8_t stuck_reg;
} mock_bus_t;

static int channel_for_address(uint8_t address)
{
    for (int channel = 0; channel < ACM8816_CHANNELS; channel++) {
        if (address == profiles[channel].address) {
            return channel;
        }
    }
    return -1;
}

static bool request_fails(mock_bus_t *bus)
{
    return ++bus->operations == bus->fail_at || bus->bus_down;
}

static bool mock_write(void *context, uint8_t address, uint8_t reg, uint8_t value)
{
    mock_bus_t *bus = context;
    const int channel = channel_for_address(address);
    assert(channel >= 0);
    if (request_fails(bus)) {
        return false;
    }
    if (reg == PAGE) {
        bus->pages[channel] = value;
    } else {
        assert(bus->inhibited);
        const uint8_t page = bus->pages[channel];
        if (page != 0 || bus->stuck_reg != reg) {
            bus->registers[channel][page][reg] = value;
        }
        if (bus->fault_on_right_play && channel == ACM8816_RIGHT && page == 0 &&
                reg == STATE && value == 3) {
            bus->registers[channel][0][FAULT1] = 1;
        }
    }
    return true;
}

static bool mock_read(void *context, uint8_t address, uint8_t reg, uint8_t *value)
{
    mock_bus_t *bus = context;
    const int channel = channel_for_address(address);
    assert(channel >= 0 && bus->pages[channel] == 0);
    if (request_fails(bus)) {
        return false;
    }
    *value = bus->registers[channel][0][reg];
    return true;
}

static void mock_delay(void *context, uint32_t duration)
{
    mock_bus_t *bus = context;
    assert(bus->inhibited);
    assert(duration == (bus->elapsed == 0 || bus->elapsed == 110 ? 10U : 100U));
    bus->elapsed += duration;
}

static void mock_inhibit(void *context, bool inhibit)
{
    mock_bus_t *bus = context;
    if (!inhibit) {
        assert(bus->registers[ACM8816_LEFT][0][STATE] == 3);
        assert(bus->registers[ACM8816_RIGHT][0][STATE] == 3);
        bus->inhibit_releases++;
    }
    bus->inhibited = inhibit;
}

static void reset_bus(mock_bus_t *bus)
{
    memset(bus, 0, sizeof(*bus));
    for (unsigned channel = 0; channel < ACM8816_CHANNELS; channel++) {
        bus->registers[channel][0][DIE_ID] = 0x16;
    }
}

static void check_programmed_profile(const mock_bus_t *bus, unsigned channel)
{
    uint8_t expected[256][256] = {{0}};
    expected[0][DIE_ID] = 0x16;
    const acm8816_profile_t *profile = &profiles[channel];
    const acm8816_reg_t *tables[] = {profile->initialization, profile->dsp};
    const size_t lengths[] = {profile->initialization_count, profile->dsp_count};
    uint8_t page = 0;
    for (size_t table = 0; table < 2; table++) {
        for (size_t i = 0; i < lengths[table]; i++) {
            const acm8816_reg_t entry = tables[table][i];
            if (entry.reg == PAGE) {
                page = entry.value;
            } else {
                expected[page][entry.reg] = entry.value;
            }
        }
    }
    expected[0][STATE] = 0x0b;
    assert(memcmp(expected, bus->registers[channel], sizeof(expected)) == 0);
}

int main(void)
{
    static mock_bus_t bus;
    const acm8816_io_t io = {
        .context = &bus, .write = mock_write, .read = mock_read,
        .delay_ms = mock_delay, .set_output_inhibit = mock_inhibit,
    };
    acm8816_pair_t pair = {0};
    acm8816_fault_report_t reports[ACM8816_CHANNELS];
    assert(acm8816_set_muted(&pair, false) == ACM8816_NOT_CONFIGURED);
    reset_bus(&bus);
    assert(acm8816_start_muted(&pair, &io, profiles) == ACM8816_OK);
    assert(bus.inhibited && bus.inhibit_releases == 0 && bus.elapsed == 220);
    const size_t start_operations = bus.operations;
    assert(start_operations == 8 + profiles[0].initialization_count + profiles[0].dsp_count +
                                  profiles[1].initialization_count + profiles[1].dsp_count);
    for (unsigned channel = 0; channel < ACM8816_CHANNELS; channel++) {
        check_programmed_profile(&bus, channel);
    }

    assert(acm8816_set_muted(&pair, false) == ACM8816_OK);
    assert(!bus.inhibited && bus.inhibit_releases == 1);
    const size_t unmute_operations = bus.operations - start_operations;
    assert(acm8816_set_muted(&pair, true) == ACM8816_OK && bus.inhibited);

    bus.registers[ACM8816_RIGHT][0][FAULT2] = 0x10; // CBC_WARN is still reported.
    assert(acm8816_poll_faults(&pair, reports) == ACM8816_OK && reports[ACM8816_RIGHT].fault2 == 0x10);
    assert(acm8816_set_muted(&pair, false) == ACM8816_OK);
    bus.registers[ACM8816_RIGHT][0][FAULT2] = 0x04;
    assert(acm8816_poll_faults(&pair, reports) == ACM8816_FAULT_ACTIVE);
    assert(bus.inhibited && reports[ACM8816_RIGHT].valid && reports[ACM8816_RIGHT].fault2 == 0x04);
    assert(acm8816_set_muted(&pair, false) == ACM8816_FAULT_ACTIVE && bus.inhibited);
    bus.registers[ACM8816_RIGHT][0][FAULT2] = 0;
    assert(acm8816_poll_faults(&pair, reports) == ACM8816_OK && bus.inhibited);
    assert(acm8816_set_muted(&pair, false) == ACM8816_OK && !bus.inhibited);
    bus.bus_down = true;
    assert(acm8816_poll_faults(&pair, reports) == ACM8816_BUS_ERROR && bus.inhibited);
    assert(!reports[ACM8816_LEFT].valid && !reports[ACM8816_RIGHT].valid);
    bus.bus_down = false;
    bus.fault_on_right_play = true;
    assert(acm8816_set_muted(&pair, false) == ACM8816_FAULT_ACTIVE && bus.inhibited);

    // A late NACK on either chip may leave writes partially applied. The
    // independent inhibit must never be released in any such transaction.
    for (size_t operation = 1; operation <= start_operations; operation++) {
        reset_bus(&bus);
        bus.fail_at = operation;
        assert(acm8816_start_muted(&pair, &io, profiles) == ACM8816_BUS_ERROR);
        assert(!pair.configured && bus.inhibited && bus.inhibit_releases == 0);
    }
    for (size_t operation = 1; operation <= unmute_operations; operation++) {
        reset_bus(&bus);
        assert(acm8816_start_muted(&pair, &io, profiles) == ACM8816_OK);
        bus.fail_at = bus.operations + operation;
        assert(acm8816_set_muted(&pair, false) == ACM8816_BUS_ERROR);
        assert(bus.inhibited && bus.inhibit_releases == 0);
        assert(bus.registers[ACM8816_LEFT][0][STATE] == 0x0b);
        assert(bus.registers[ACM8816_RIGHT][0][STATE] == 0x0b);
        assert(acm8816_set_muted(&pair, false) == ACM8816_OK && !bus.inhibited);
    }

    reset_bus(&bus);
    bus.registers[ACM8816_RIGHT][0][DIE_ID] = 0;
    assert(acm8816_start_muted(&pair, &io, profiles) == ACM8816_WRONG_DEVICE);
    assert(bus.inhibited && bus.operations == 4 && !pair.configured);

    reset_bus(&bus);
    acm8816_profile_t unsafe[] = {profiles[ACM8816_LEFT], profiles[ACM8816_RIGHT]};
    static const acm8816_reg_t play[] = {{PAGE, 0}, {STATE, 3}};
    unsafe[ACM8816_RIGHT].dsp = play;
    unsafe[ACM8816_RIGHT].dsp_count = sizeof(play) / sizeof(play[0]);
    assert(acm8816_start_muted(&pair, &io, unsafe) == ACM8816_INVALID_ARGUMENT);
    assert(bus.inhibited && bus.operations == 0);
    unsafe[ACM8816_RIGHT] = unsafe[ACM8816_LEFT];
    assert(acm8816_start_muted(&pair, &io, unsafe) == ACM8816_INVALID_ARGUMENT);
    assert(bus.inhibited && bus.operations == 0);

    reset_bus(&bus);
    for (unsigned ch = 0; ch < ACM8816_CHANNELS; ch++) {
        bus.registers[ch][0][0x0b] = 0x2b;
        bus.registers[ch][0][0x24] = 0x40;
    }
    assert(acm8816_start_r42_muted(&pair, &io, profiles) == ACM8816_OK);
    assert(bus.inhibited && bus.inhibit_releases == 0);
    for (unsigned ch = 0; ch < ACM8816_CHANNELS; ch++) {
        assert(bus.registers[ch][0][0x0b] == 0x28);
        assert(bus.registers[ch][0][0x23] == 0x2b);
        assert(bus.registers[ch][0][0x24] == 0x45);
    }
    const size_t r42_start = bus.operations;
    assert(acm8816_r42_format(&pair, 48000, 24) == ACM8816_OK);
    const size_t r42_ready = bus.operations;
    assert(acm8816_set_muted(&pair, false) == ACM8816_OK && !bus.inhibited);
    const size_t r42_total = bus.operations;
    bus.registers[ACM8816_LEFT][0][0x0b] = 0x2b;
    assert(acm8816_set_muted(&pair, false) == ACM8816_GPIO_MISMATCH);
    assert(bus.inhibited && !pair.configured);
    const uint8_t role_regs[] = {0x0b, 0x23, 0x24};
    for (size_t i = 0; i < sizeof(role_regs); ++i) {
        reset_bus(&bus);
        bus.stuck_reg = role_regs[i];
        assert(acm8816_start_r42_muted(&pair, &io, profiles) == ACM8816_GPIO_MISMATCH);
        assert(bus.inhibited && !pair.configured);
    }
    for (size_t op = 1; op <= r42_total; ++op) {
        reset_bus(&bus);
        bus.fail_at = op;
        acm8816_result_t status = acm8816_start_r42_muted(&pair, &io, profiles);
        if (op > r42_start) {
            assert(status == ACM8816_OK);
            status = acm8816_r42_format(&pair, 48000, 24);
        }
        if (op > r42_ready) {
            assert(status == ACM8816_OK);
            status = acm8816_set_muted(&pair, false);
        }
        assert(status == ACM8816_BUS_ERROR && bus.inhibited && bus.inhibit_releases == 0);
    }
    reset_bus(&bus);
    assert(acm8816_start_r42_muted(&pair, &io, profiles) == ACM8816_OK);
    const uint32_t rates[] = {44100, 48000, 88200, 96000};
    const uint8_t widths[] = {16, 24, 32};
    const uint8_t expected_fmt[] = {0, 2, 3};
    for (size_t r = 0; r < 4; r++) {
        for (size_t b = 0; b < 3; b++) {
            assert(acm8816_r42_format(&pair, rates[r], widths[b]) == ACM8816_OK);
            assert(bus.inhibited);
            for (int ch = 0; ch < 2; ch++) {
                assert(bus.registers[ch][0][7] == ((r % 2 ? 0 : 0xc0) | expected_fmt[b]));
                assert(bus.registers[ch][0][8] == 0);
            }
        }
    }
    bus.stuck_reg = 7;
    assert(acm8816_r42_format(&pair, 44100, 16) == ACM8816_FORMAT_MISMATCH);
    assert(!pair.configured && bus.inhibited);
    reset_bus(&bus);
    acm8816_profile_t reversed[] = {profiles[1], profiles[0]};
    assert(acm8816_start_r42_muted(&pair, &io, reversed) == ACM8816_INVALID_ARGUMENT);
    assert(bus.inhibited && !pair.configured);
    printf("PASS: R4.2 GPIO roles, active inhibit, reversed addresses and %zu I2C failures\n", r42_total);

    printf("PASS: stereo configuration, mute/unmute, fault handling, and %zu injected I2C failures (%zu start, %zu unmute)\n",
           start_operations + unmute_operations, start_operations, unmute_operations);
}
