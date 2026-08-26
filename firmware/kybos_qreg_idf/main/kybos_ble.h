// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0
//
// The BLE GATT server, on NimBLE. Same service, same three characteristics,
// same UUIDs and same framing as the Arduino/Bluedroid build — the host
// (host/capture.py) cannot tell the two apart.

#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// Start the radio: init NimBLE, register the GATT service, advertise.
// One-way by design, exactly like the sketch: there is no stop. Power-cycle
// to get back to a radio-silent baseline. Safe to call more than once.
void kybos_ble_start(void);

// Re-advertise after a disconnect, or on demand (button long-press / 'w').
void kybos_ble_advertise(void);

bool kybos_ble_started(void);
bool kybos_ble_connected(void);

// A central is connected AND has subscribed to DATA — i.e. it is actually
// consuming the stream. This is the ownership test for the exactly-once rule;
// a central that connects but never subscribes does not take the stream away
// from USB.
bool kybos_ble_consuming(void);

// Notify the DATA characteristic. Returns true if the frame was handed to the
// stack. A full mbuf pool (host not draining) drops the frame rather than
// blocking the sampler — the host's sequence counter sees the gap.
bool kybos_ble_notify(const uint8_t *data, size_t len);

// Publish the status JSON served by the STAT characteristic's read handler.
void kybos_ble_set_status(const char *json);

// Provided by the main module: one byte, one command. Called from the NimBLE
// host task when a central writes CTRL.
void kybos_handle_command(char c);
