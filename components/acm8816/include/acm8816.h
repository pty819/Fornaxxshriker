#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { ACM8816_LEFT, ACM8816_RIGHT, ACM8816_CHANNELS };

typedef struct {
    uint8_t reg;
    uint8_t value;
} acm8816_reg_t;

typedef struct {
    uint8_t address; // 7-bit I2C address, selected by the board's ADR strap.
    const acm8816_reg_t *initialization;
    size_t initialization_count;
    const acm8816_reg_t *dsp;
    size_t dsp_count;
} acm8816_profile_t;

typedef struct {
    void *context;
    bool (*write)(void *context, uint8_t address, uint8_t reg, uint8_t value);
    bool (*read)(void *context, uint8_t address, uint8_t reg, uint8_t *value);
    void (*delay_ms)(void *context, uint32_t duration);
    // Must inhibit both outputs independently of I2C, including during partial writes.
    void (*set_output_inhibit)(void *context, bool inhibit);
} acm8816_io_t;

typedef enum {
    ACM8816_OK,
    ACM8816_INVALID_ARGUMENT,
    ACM8816_NOT_CONFIGURED,
    ACM8816_BUS_ERROR,
    ACM8816_WRONG_DEVICE,
    ACM8816_FAULT_ACTIVE,
} acm8816_result_t;

typedef struct {
    uint8_t fault1;
    uint8_t fault2;
    bool valid;
} acm8816_fault_report_t;

typedef struct {
    acm8816_io_t io;
    uint8_t address[ACM8816_CHANNELS];
    bool configured;
} acm8816_pair_t;

// Call functions from one task, or serialize them externally. Supplies and PDN
// must already be ready for I2C. A new pair may be zero initialized.
acm8816_result_t acm8816_start_muted(acm8816_pair_t *pair, const acm8816_io_t *io,
                                    const acm8816_profile_t profiles[ACM8816_CHANNELS]);
// Unmuting requires valid input clocks and no reported fault on either chip.
acm8816_result_t acm8816_set_muted(acm8816_pair_t *pair, bool muted);
// Poll with steady input clocks. On fault or read failure the controller inhibits
// both outputs. The caller explicitly requests unmute after recovery.
acm8816_result_t acm8816_poll_faults(acm8816_pair_t *pair,
                                    acm8816_fault_report_t reports[ACM8816_CHANNELS]);
