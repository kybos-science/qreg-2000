// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0

// The avalanche bias rail: what makes it, and its only off switch.
//
// rev A: a TPS61040 boost behind an enable pin.
// rev B: a 7-stage Dickson charge pump clocked by the MCU. It has no enable
//        pin; the rail exists only while the clock runs.

#pragma once
#include <stdbool.h>
#include <stdint.h>

#include "kybos_pins.h"

#ifdef KYBOS_PRODUCT_BOARD
void kybos_hv_init(void);            // configures the rail and turns it on
void kybos_hv_set(bool on);
bool kybos_hv_on(void);

// False while a rail that was just switched on is still charging.
bool kybos_hv_settled(uint32_t now_ms);

// Pump clock in Hz, counted on the PUMP_A pin itself. 0 on rev A or when off.
uint32_t kybos_hv_pump_hz(void);
#endif
