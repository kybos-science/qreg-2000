// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0

// The rev B piezo sounder. It sits near the avalanche front end, so it is
// silent whenever anything is listening to the entropy stream.

#pragma once
#include <stdbool.h>
#include <stdint.h>

#include "kybos_pins.h"

#ifdef KYBOS_REV_B
typedef enum { SOUND_ROLL0, SOUND_ROLL1, SOUND_PAIRING, SOUND_TEST } sound_t;

void kybos_piezo_init(void);
void kybos_piezo_play(sound_t s);    // ignored during acquisition
void kybos_piezo_stop(void);
void kybos_piezo_tick(uint32_t now_ms);

// Plays SOUND_TEST regardless of the acquisition gate. The caller discards
// every sample taken until kybos_piezo_busy() is false.
void kybos_piezo_test(void);
bool kybos_piezo_busy(void);

bool kybos_acquiring(void);          // implemented in kybos_qreg.c
#endif
