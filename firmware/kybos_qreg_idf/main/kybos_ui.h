// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0
//
// The product face: five pips, the collapse button, and the two truth-tellers.
// Compiled out entirely on the plain bench profile, which has no face — there
// the STATUS LED is a bare GPIO driven from the health check in kybos_qreg.c.
//
// Nothing in here may block, and nothing in here may touch the entropy stream
// except through the sampler's side tap.

#pragma once
#include <stdbool.h>
#include <stdint.h>

#include "kybos_pins.h"

#ifdef KYBOS_FACE
void kybos_ui_init(void);
void kybos_ui_tick(uint32_t now_ms);

// Contributions to the status JSON (additive fields; see buildStatus).
uint32_t kybos_ui_rolls(void);
int kybos_ui_last_roll(void);
const char *kybos_ui_power_name(void);
uint32_t kybos_ui_vbat_mv(void);
bool kybos_ui_usb_present(void);

// Implemented in kybos_qreg.c — the UI's view of the rest of the firmware.
bool kybos_link_active(void);      // a host is actually listening
bool kybos_usb_attached(void);     // a USB host is present
bool kybos_healthy(void);          // last health block passed
void kybos_status_rebuild(void);   // re-render the status JSON now
#endif
