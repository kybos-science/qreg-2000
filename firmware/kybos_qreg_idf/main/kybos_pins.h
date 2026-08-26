// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0
//
// Board profiles and pin map — a straight port of the profile table at the top
// of firmware/kybos_qreg/kybos_qreg.ino. The three profiles and every pin
// number are IDENTICAL to the Arduino build; only the flag plumbing changed:
// the Arduino build passes -DKYBOS_REV_A via compiler.cpp.extra_flags, this
// one takes -DKYBOS_PROFILE=reva|bench|benchpins on the idf.py command line
// (see main/CMakeLists.txt) and derives the same macros below.

#pragma once

#if !defined(KYBOS_REV_A)
#define KYBOS_BENCH
#endif
#if defined(KYBOS_REV_A) && !defined(KYBOS_BENCH_PINS)
#define KYBOS_PRODUCT_BOARD
#endif

#define BIT_PIN_A 0   // GPIO0 — channel A comparator (10k pullup to 3V3)
#define BIT_PIN_B 1   // GPIO1 — channel B comparator (10k pullup to 3V3)
#define LED_PIN   15  // GPIO15 — STATUS LED (rev A: blue center pip), ACTIVE LOW

#ifdef KYBOS_PRODUCT_BOARD
#define HV_EN_PIN 3   // GPIO3 — rev A board ONLY: TPS61040 boost enable (100k pullup)
#else
// XIAO bench hardware: GPIO3/GPIO14 are Seeed's FM8625H RF-switch controls.
// GPIO3 must be driven LOW to power the switch at all, then GPIO14 selects the
// antenna: LOW = onboard ceramic, HIGH = u.FL. Driving GPIO3 HIGH (as HV_EN
// does on the product board) leaves the switch off and BLE degraded or dead.
// Unlike the Arduino build there is no XIAO variant initVariant() to do this
// for us — under IDF the pins come up as inputs, so setting them here is not a
// re-assertion but the ONLY place it happens.
#define RF_SW_EN_PIN  3   // GPIO3 — RF switch enable, ACTIVE LOW
#define RF_SW_ANT_PIN 14  // GPIO14 — LOW = onboard ceramic antenna
#endif

#ifdef KYBOS_REV_A
#define LED_ROLL0_PIN   18  // IO18 — red SW pip: roll result 0 / NO
#define LED_ROLL1_PIN   19  // IO19 — emerald NE pip: roll result 1 / YES
#define LED_NW_PIN      20  // IO20 — white NW pip: power truth-teller
#define LED_SE_PIN      21  // IO21 — white SE pip: link truth-teller
#define CHRG_SENSE_PIN  22  // IO22 — TP4056 CHRG, open-drain + 100k pullup (low = charging)
#define STDBY_SENSE_PIN 23  // IO23 — TP4056 STDBY, open-drain + 100k pullup (low = full)
#ifdef KYBOS_BENCH_PINS
// GPIO17 is UART0 RX, which the console claims at boot; kybos_ui_init()
// reconfigures it as a plain input, so console stdin stops working on this
// profile. Nothing reads stdin — the console is output-only here.
#define BUTTON_PIN    17               // GPIO17 (UART0 RX, undriven) — button to GND
#define VBAT_ADC_PIN  2                // GPIO2 — the only spare ADC1 pad on the XIAO
#define VBAT_ADC_CHAN ADC_CHANNEL_2
#else
#define BUTTON_PIN    2                // IO2 — collapse button, ext. 10k pullup + RC
#define VBAT_ADC_PIN  6                // IO6 — battery voltage, VBAT/2
#define VBAT_ADC_CHAN ADC_CHANNEL_6
#endif
#endif  // KYBOS_REV_A
