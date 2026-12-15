#pragma once

#include <stdbool.h>
#include "driver/i2c_master.h"

// The two PCB revisions use the same connector but drive pins 17/18 in
// opposite directions. The build links exactly one implementation.
void amp_link_init(void);
void amp_link_mute(bool inhibit);
void amp_link_shutdown(void);
bool amp_link_start(i2c_master_bus_handle_t bus);
// A non-blocking check, also used in the unmute critical section.
// R4.2 has no sideband feedback, and relies on I2C failures after startup.
bool amp_link_enabled(void);
void amp_link_log_failure(void);
