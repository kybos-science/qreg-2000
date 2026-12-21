// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0

// The five face pips. Brightness is 0..255 "logical", scaled per pip.
//
// rev A drives them as active-low LEDC PWM pins. rev B drives them as DC
// currents from a PCA9955B over I2C, with every change ramped.

#pragma once
#include <stdbool.h>
#include <stdint.h>

#include "kybos_pins.h"

#ifdef KYBOS_FACE
typedef enum { PIP_STATUS, PIP_ROLL0, PIP_ROLL1, PIP_NW, PIP_SE, PIP_COUNT } pip_t;

void pips_init(void);
void pip_write(pip_t p, uint8_t b);
void pip_fade(pip_t p, uint8_t to, uint32_t ms);   // non-blocking
void pips_tick(uint32_t now_ms);

#ifdef KYBOS_REV_B
// Ramps every pip dark and holds it there, leaving the 5 V rail's load static.
// The face resumes at its current state on release.
void pips_hold(bool hold);
bool pips_held(void);

// Lights every pip and asks the driver which are open or shorted. Blocks for
// about 50 ms. Bit n of each mask is pip_t n.
void pips_lamp_test(void);
bool pips_present(void);             // the driver answers on I2C
uint8_t pips_open_mask(void);
uint8_t pips_short_mask(void);
#endif
#endif
