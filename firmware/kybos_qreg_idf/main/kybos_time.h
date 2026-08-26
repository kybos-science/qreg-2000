// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <stdint.h>
#include "esp_timer.h"

// The Arduino millis(). Every timing comparison in the UI is written as a
// wrapping unsigned/signed difference, so truncating the 64-bit microsecond
// clock to 32-bit milliseconds keeps that arithmetic identical to the sketch.
static inline uint32_t kybos_millis(void) {
  return (uint32_t)(esp_timer_get_time() / 1000);
}
