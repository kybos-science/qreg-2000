// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0
//
// The entropy pipeline: timer ISR -> XOR -> Von Neumann (-> PRNG whitening, not on rev B) ->
// ring buffer, plus the per-block health check that guards it.
//
// This is the part of the firmware that must NOT drift: the conditioning is
// what docs/VALIDATION.md's NIST-style battery was run against, so the bit
// arithmetic below is a line-for-line port of the sketch's onSample(), down to
// the order of the XOR and the discard rule. Only the platform calls changed
// (Arduino hw_timer -> gptimer, noInterrupts() -> a portMUX critical section).

#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "kybos_pins.h"

// Output bits per health-check block, and the calibration criterion.
#define KYBOS_CAL_BLOCK_BITS 20000u
#define KYBOS_Z_LIMIT 2.5f

// How far the measured Von Neumann yield may sit from the yield predicted by
// the raw channel duties before the block is called unhealthy. Measured gap in
// normal operation is +/-0.003 across 100-200 kHz; with the avalanche bias
// switched off it was -0.314. 0.02 is a hundredfold margin on the former and a
// fifteenfold margin to the latter.
#define KYBOS_YIELD_GAP_LIMIT 0.02f

typedef struct {
  float raw_duty_a;    // per-channel raw duty cycle, last block
  float raw_duty_b;
  float z;             // monobit z-score of the conditioned output bits
  float vn_yield;      // accepted output bits per Von Neumann pair
  float yield_pred;    // 2q(1-q) predicted from the two raw duties
  float yield_gap;     // vn_yield - yield_pred; the dead-source detector
  bool ok;             // duty guard AND yield gap AND |z| AND not stalled
  bool stalled;        // no calibration block completed in time — see kybos_health_tick()
  uint32_t blocks;     // blocks checked since boot
  uint32_t failed;     // of which failed
  uint32_t dropped;    // ring-buffer overruns, in bytes
} kybos_health_t;

// Start sampling at the given rate (Hz). Call once.
void kybos_sampler_init(uint32_t hz);

// Change the sample rate. Resets the counters and flushes the pipeline, so
// the host must discard roughly a second of data across the switch.
void kybos_sampler_set_rate(uint32_t hz);
uint32_t kybos_sampler_rate(void);

// Drop everything in flight: the half-formed byte, the pending Von Neumann
// sample, the ring buffer and the block counters.
void kybos_sampler_reset(void);

// Copy up to max_len conditioned bytes out of the ring. Returns how many.
size_t kybos_sampler_read(uint8_t *dst, size_t max_len);

// ---- diagnostics (the self-test / QA path) ----
//
// These exist so that a unit can be trusted WITHOUT a logic analyser. They
// are bounded and self-reverting by design: a diagnostic left switched on
// would silently produce output that is not the validated conditioned stream,
// which is the one thing this firmware must never do by accident. Every one of
// them is reported in the status JSON while active.

// Capture raw, unconditioned channel samples. The ISR packs four sample-PAIRS
// per byte: channel A in the low nibble, channel B in the high nibble, LSB
// earliest. Streaming reverts to the conditioned output automatically once
// `pairs` samples have been emitted -- there is no way to leave it on.
//
// 1,000,000 pairs = 250 kB = 10 s at 100 kHz, which meets SP 800-90B's
// minimum sequential dataset (1,000,000 samples) for each channel in one go.
void kybos_raw_capture(uint32_t pairs);
bool kybos_raw_active(void);

// Bypass the xorshift32 whitening XOR, leaving the Von Neumann output bare.
// The point is falsifiability: if the stream only passes a statistical battery
// with the PRNG engaged, the PRNG is carrying the result and the physical
// source is not. It must pass with this off.
#ifdef KYBOS_WHITENING
void kybos_prng_set(bool enabled);
#endif
bool kybos_prng_enabled(void);       // always false on rev B, which has no PRNG

// ---- the authenticity test: measure the noise source's correlation time ----
//
// No statistical test on the output can distinguish a good PRNG from a physical
// source -- that is a theorem, not a shortcoming of our tests. What CAN be
// shown is that the output carries a physical constant that no PRNG has.
//
// Avalanche noise is bandwidth-limited. Sample it faster than its correlation
// time and successive samples agree; sample slower and they are independent.
// The decay of that agreement with lag is a property of the junction and the
// band-pass amp, and it is measurable. A PRNG has NO correlation time: its
// successive outputs are independent at every rate, so its autocorrelation
// function is a delta at lag 0 and zero everywhere else.
//
// *** THIS DOES NOT WORK YET. Do not use it as evidence of anything. ***
//
// The intent: capture KYBOS_BURST_N samples in a tight loop with the sampler
// timer stopped, record how long it took, and let the host convert lag into
// nanoseconds to read off the correlation time.
//
// Measured 2026-08-22, and it fails against ground truth. The loop averages
// ~252 ns per sample -- about 40 CPU cycles at 160 MHz for one register read
// and a store, which is far too slow and is the tell: it stalls on flash-cache
// misses and variable APB latency, so the sampling is JITTERED by more than the
// correlation time it is trying to measure. The result is a sequence that looks
// memoryless when it must not be:
//
//                        duty     r(1)     mean run   memoryless
//   logic analyser@250ns 0.374   +0.5506     4.75        2.14
//   this burst   @252ns  0.498   +0.0188     2.04        2.00
//
// A CPU loop cannot sample uniformly enough. The fix is hardware-timed capture
// into DMA -- PARLIO RX on the C6 clocks GPIOs into memory with no jitter --
// which is the same mechanism that would lift the continuous sample rate from
// the ISR's 200-300 kHz ceiling toward the ~800 kHz the analog supports.
// Until then the correlation time is only measurable with a logic analyser.
#define KYBOS_BURST_N 4096
void kybos_burst_capture(void);
const uint8_t *kybos_burst_data(void);      // one byte per sample: bit0=A, bit1=B
uint32_t kybos_burst_micros(void);          // wall time the burst took

// ---- roll side tap (rev A collapse button) ----
//
// Ask for one conditioned bit to be DIVERTED from the stream: the ISR answers
// with the next output bit, which is then never packed and never streamed. It
// still counts in the health statistics. No bit is ever used twice, and the
// stream continues with the bit after it — see the NIST-comparability note in
// the sketch header.
void kybos_tap_request(void);
bool kybos_tap_take(uint8_t *bit);   // true (and writes *bit) once ready
void kybos_tap_discard(void);        // drop any bit tapped for a frame that never showed

// ---- health ----
// Ring-buffer overruns since boot, read live rather than at block granularity
// (the health struct's copy only advances once per calibration block).
uint32_t kybos_dropped_bytes(void);

// Clock-driven stall watchdog. Call every loop pass. Every other health check
// is driven by the output stream, so a total source failure — which stops the
// stream — silently freezes them all at their last good values. This one is
// driven by the clock instead. See the comment on the implementation.
void kybos_health_tick(uint32_t now_ms);

bool kybos_health_due(void);                 // a full calibration block is available
void kybos_health_check(void);               // consume the block, update the stats
const kybos_health_t *kybos_health(void);
