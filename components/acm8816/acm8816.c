#include "acm8816.h"

enum {
    PAGE_SELECT = 0x00,
    STATE_CTRL = 0x04,
    DIE_ID_REG = 0x15,
    FAULT_RPT1 = 0x17,
    FAULT_RPT2 = 0x18,
    ACM8816_DIE_ID = 0x16,
    STATE_DIGITAL_OFF = 0x00,
    STATE_DRIVER_OFF = 0x02,
    STATE_PLAY = 0x03,
    STATE_PLAY_MUTED = STATE_PLAY | 0x08,
    FAULT_RPT2_MASK = 0xec, // Excludes CBC_WARN and the two reserved bits.
};

static bool select_page_zero(acm8816_pair_t *pair, unsigned channel)
{
    return pair->io.write(pair->io.context, pair->address[channel], PAGE_SELECT, 0);
}

static bool set_channel_state(acm8816_pair_t *pair, unsigned channel, uint8_t state)
{
    return select_page_zero(pair, channel) &&
           pair->io.write(pair->io.context, pair->address[channel], STATE_CTRL, state);
}

static bool mute_pair(acm8816_pair_t *pair)
{
    pair->io.set_output_inhibit(pair->io.context, true);
    bool ok = true;
    for (unsigned channel = 0; channel < ACM8816_CHANNELS; channel++) {
        if (!set_channel_state(pair, channel, STATE_PLAY_MUTED)) {
            ok = false;
        }
    }
    return ok;
}

static bool muted_configuration(const acm8816_reg_t *table, size_t count)
{
    if (!table || count == 0 || table[0].reg != PAGE_SELECT) {
        return false;
    }
    uint8_t page = 0;
    for (size_t i = 0; i < count; i++) {
        if (table[i].reg == PAGE_SELECT) {
            page = table[i].value;
        } else if (page == 0 && table[i].reg == STATE_CTRL &&
                   table[i].value != STATE_DIGITAL_OFF && table[i].value != STATE_DRIVER_OFF) {
            return false;
        }
    }
    return true;
}

static bool write_table(acm8816_pair_t *pair, unsigned channel,
                        const acm8816_reg_t *table, size_t count)
{
    for (size_t i = 0; i < count; i++) {
        if (!pair->io.write(pair->io.context, pair->address[channel], table[i].reg, table[i].value)) {
            return false;
        }
    }
    return true;
}

// ACM8816 V1.1, pp. 31-32, 39-40. Override the ambiguous GPIO1 reset
// assignment. Only change OE and function bits, preserving the other bits.
static acm8816_result_t r42_pins(acm8816_pair_t *pair, unsigned channel, bool program)
{
    static const acm8816_reg_t roles[] = {
        {0x24, 0x05}, // GPIO3 input MUTE, active high
        {0x0b, 0x28}, // GPIO1 output WARNZ
        {0x23, 0x2b}, // GPIO2 output FAULTZ
    };
    const uint8_t mask = 0x3f;
    const uint8_t addr = pair->address[channel];
    if (!select_page_zero(pair, channel)) {
        return ACM8816_BUS_ERROR;
    }
    for (size_t i = 0; i < sizeof(roles) / sizeof(roles[0]); ++i) {
        uint8_t value;
        if (!pair->io.read(pair->io.context, addr, roles[i].reg, &value)) {
            return ACM8816_BUS_ERROR;
        }
        if (program) {
            const uint8_t updated = (value & ~mask) | roles[i].value;
            if (!pair->io.write(pair->io.context, addr, roles[i].reg, updated) ||
                    !pair->io.read(pair->io.context, addr, roles[i].reg, &value)) {
                return ACM8816_BUS_ERROR;
            }
        }
        if ((value & mask) != roles[i].value) {
            return ACM8816_GPIO_MISMATCH;
        }
    }
    return ACM8816_OK;
}

static acm8816_result_t start_pair(acm8816_pair_t *pair, const acm8816_io_t *io,
                                   const acm8816_profile_t profiles[ACM8816_CHANNELS], bool r42)
{
    if (!pair || !io || !io->set_output_inhibit) {
        return ACM8816_INVALID_ARGUMENT;
    }
    io->set_output_inhibit(io->context, true);
    pair->configured = false;
    pair->r42_gpio = r42;
    if (!profiles || !io->read || !io->write || !io->delay_ms ||
            profiles[ACM8816_LEFT].address == profiles[ACM8816_RIGHT].address) {
        return ACM8816_INVALID_ARGUMENT;
    }
    for (unsigned channel = 0; channel < ACM8816_CHANNELS; channel++) {
        const acm8816_profile_t *profile = &profiles[channel];
        if ((r42 && profile->address != 0x40 + channel) || profile->address < 0x40 || profile->address > 0x43 ||
                !muted_configuration(profile->initialization, profile->initialization_count) ||
                !muted_configuration(profile->dsp, profile->dsp_count)) {
            return ACM8816_INVALID_ARGUMENT;
        }
        pair->address[channel] = profile->address;
    }
    pair->io = *io;
    for (unsigned channel = 0; channel < ACM8816_CHANNELS; channel++) {
        uint8_t id;
        if (!select_page_zero(pair, channel) ||
                !io->read(io->context, pair->address[channel], DIE_ID_REG, &id)) {
            return ACM8816_BUS_ERROR;
        }
        if (id != ACM8816_DIE_ID) {
            return ACM8816_WRONG_DEVICE;
        }
    }

    for (unsigned channel = 0; channel < ACM8816_CHANNELS; channel++) {
        const acm8816_profile_t *profile = &profiles[channel];
        if (!write_table(pair, channel, profile->initialization, profile->initialization_count)) {
            return ACM8816_BUS_ERROR;
        }
        io->delay_ms(io->context, 10);
        if (!write_table(pair, channel, profile->dsp, profile->dsp_count)) {
            return ACM8816_BUS_ERROR;
        }
        io->delay_ms(io->context, 100);
        if (r42) {
            const acm8816_result_t pins = r42_pins(pair, channel, true);
            if (pins != ACM8816_OK) {
                return pins;
            }
        }
    }
    for (unsigned channel = 0; channel < ACM8816_CHANNELS; channel++) {
        if (!set_channel_state(pair, channel, STATE_PLAY_MUTED)) {
            return ACM8816_BUS_ERROR;
        }
    }
    pair->configured = true;
    return ACM8816_OK;
}

acm8816_result_t acm8816_start_muted(acm8816_pair_t *pair, const acm8816_io_t *io,
                                    const acm8816_profile_t profiles[ACM8816_CHANNELS])
{
    return start_pair(pair, io, profiles, false);
}

acm8816_result_t acm8816_start_r42_muted(acm8816_pair_t *pair, const acm8816_io_t *io,
                                        const acm8816_profile_t profiles[ACM8816_CHANNELS])
{
    return start_pair(pair, io, profiles, true);
}

acm8816_result_t acm8816_r42_format(acm8816_pair_t *pair, uint32_t rate, uint8_t bits)
{
    if (!pair || !pair->configured || !pair->r42_gpio) {
        return ACM8816_NOT_CONFIGURED;
    }
    pair->io.set_output_inhibit(pair->io.context, true);
    pair->configured = false;
    const bool family44 = rate == 44100 || rate == 88200;
    if ((!family44 && rate != 48000 && rate != 96000) ||
            (bits != 16 && bits != 24 && bits != 32)) {
        return ACM8816_INVALID_ARGUMENT;
    }
    // V1.1 pp. 14-15, 30: Philips I2S, no additional shift. 24-bit
    // samples occupy the most significant bits of 32-bit wire slots.
    const uint8_t fmt = (family44 ? 0xc0 : 0) | (bits == 16 ? 0 : bits == 24 ? 2 : 3);
    for (unsigned ch = 0; ch < ACM8816_CHANNELS; ++ch) {
        const uint8_t addr = pair->address[ch];
        uint8_t value, shift;
        if (!set_channel_state(pair, ch, STATE_PLAY_MUTED) ||
                !pair->io.write(pair->io.context, addr, 0x07, fmt) ||
                !pair->io.write(pair->io.context, addr, 0x08, 0) ||
                !pair->io.read(pair->io.context, addr, 0x07, &value) ||
                !pair->io.read(pair->io.context, addr, 0x08, &shift)) {
            return ACM8816_BUS_ERROR;
        }
        if (value != fmt || shift != 0) {
            return ACM8816_FORMAT_MISMATCH;
        }
    }
    pair->configured = true;
    return ACM8816_OK;
}

acm8816_result_t acm8816_poll_faults(acm8816_pair_t *pair,
                                    acm8816_fault_report_t reports[ACM8816_CHANNELS])
{
    if (!pair || !reports) {
        return ACM8816_INVALID_ARGUMENT;
    }
    reports[ACM8816_LEFT] = reports[ACM8816_RIGHT] = (acm8816_fault_report_t){0};
    if (!pair->configured) {
        return ACM8816_NOT_CONFIGURED;
    }

    bool fault = false;
    bool bus_error = false;
    for (unsigned channel = 0; channel < ACM8816_CHANNELS; channel++) {
        acm8816_fault_report_t *report = &reports[channel];
        const uint8_t address = pair->address[channel];
        report->valid = select_page_zero(pair, channel) &&
                        pair->io.read(pair->io.context, address, FAULT_RPT1, &report->fault1) &&
                        pair->io.read(pair->io.context, address, FAULT_RPT2, &report->fault2);
        bus_error |= !report->valid;
        fault |= report->valid && (report->fault1 || (report->fault2 & FAULT_RPT2_MASK));
        if (bus_error || fault) {
            pair->io.set_output_inhibit(pair->io.context, true);
        }
    }
    if (bus_error || fault) {
        if (!mute_pair(pair) || bus_error) {
            return ACM8816_BUS_ERROR;
        }
        return ACM8816_FAULT_ACTIVE;
    }
    return ACM8816_OK;
}

acm8816_result_t acm8816_set_muted(acm8816_pair_t *pair, bool muted)
{
    if (!pair || !pair->configured) {
        return ACM8816_NOT_CONFIGURED;
    }
    if (muted) {
        return mute_pair(pair) ? ACM8816_OK : ACM8816_BUS_ERROR;
    }

    pair->io.set_output_inhibit(pair->io.context, true);
    if (pair->r42_gpio) {
        for (unsigned channel = 0; channel < ACM8816_CHANNELS; ++channel) {
            const acm8816_result_t pins = r42_pins(pair, channel, false);
            if (pins != ACM8816_OK) {
                pair->configured = false;
                return pins;
            }
        }
    }
    acm8816_fault_report_t reports[ACM8816_CHANNELS];
    const acm8816_result_t result = acm8816_poll_faults(pair, reports);
    if (result != ACM8816_OK) {
        return result;
    }
    for (unsigned channel = 0; channel < ACM8816_CHANNELS; channel++) {
        if (!set_channel_state(pair, channel, STATE_PLAY)) {
            mute_pair(pair);
            return ACM8816_BUS_ERROR;
        }
    }
    // A fault can arise when either channel enters Play. Leave the independent
    // inhibit asserted until both channels have been checked again.
    const acm8816_result_t play_result = acm8816_poll_faults(pair, reports);
    if (play_result == ACM8816_OK) {
        pair->io.set_output_inhibit(pair->io.context, false);
    }
    return play_result;
}
