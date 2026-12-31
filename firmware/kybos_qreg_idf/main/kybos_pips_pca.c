// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0

#include "kybos_pips.h"

#ifdef KYBOS_REV_B

#include <string.h>

#include "driver/i2c_master.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "kybos_time.h"

static const char *TAG = "kybos-pips";

#define PCA_ADDR 0x01                // AD0 = AD1 = AD2 = GND
#define PCA_I2C_HZ 400000
#define PCA_TIMEOUT_MS 5
#define REG_AUTO_INC 0x80
#define REG_MODE1 0x00
#define REG_MODE2 0x01
#define REG_LEDOUT0 0x02
#define REG_IREF8 0x20
#define REG_EFLAG2 0x48
#define MODE1_RUN 0x00               // awake, no sub-call or all-call addresses
#define MODE2_CLRERR 0x10

// All five pips sit on outputs 8..15.
#define FIRST_OUT 8
static const uint8_t PIP_OUT[PIP_COUNT] = {
    [PIP_STATUS] = 13, [PIP_ROLL0] = 8, [PIP_ROLL1] = 14, [PIP_NW] = 15, [PIP_SE] = 9,
};

// Full-scale current per pip, in steps of 75 uA (R54 = 3.0k). Untuned.
static const uint8_t PIP_SCALE[PIP_COUNT] = {
    [PIP_STATUS] = 100,   // blue centre
    [PIP_ROLL0] = 140,    // red SW
    [PIP_ROLL1] = 110,    // emerald NE
    [PIP_NW] = 60,        // white NW
    [PIP_SE] = 60,        // white SE
};

// The pips share the 5 V rail with the comparators. A ramp slower than the
// comparator reference's 1 ms tracking keeps a pip change out of the bits.
#define RAMP_MS 12u
#define RELEASE_MS 200u

typedef struct {
  uint8_t from, to, cur;             // current-DAC codes
  uint8_t want;                      // the face's request, remembered while held
  uint32_t t0, ms;
} ramp_t;

static ramp_t s_ramp[PIP_COUNT];
static uint8_t s_sent[8];
static bool s_present, s_held;
static uint8_t s_open, s_short;
static i2c_master_dev_handle_t s_dev;

static esp_err_t pca_write(const uint8_t *buf, size_t n) {
  return i2c_master_transmit(s_dev, buf, n, PCA_TIMEOUT_MS);
}

static void pca_setup(void) {
  const uint8_t mode[] = {REG_MODE1, MODE1_RUN};
  // Server keeps every LEDOUT disabled, including across lamp tests.
  uint8_t out[5] = {REG_AUTO_INC | REG_LEDOUT0, 0, 0, 0, 0};
#ifndef KYBOS_DARK
  for (int p = 0; p < PIP_COUNT; p++)
    out[1 + PIP_OUT[p] / 4] |= (uint8_t)(1u << (2 * (PIP_OUT[p] % 4)));
  s_present = pca_write(mode, sizeof(mode)) == ESP_OK && pca_write(out, sizeof(out)) == ESP_OK;
#else
  // Clear any state retained by the driver across an MCU-only reset.
  const uint8_t zero[9] = {REG_AUTO_INC | REG_IREF8};
  s_present = pca_write(out, sizeof(out)) == ESP_OK &&
              pca_write(zero, sizeof(zero)) == ESP_OK && pca_write(mode, sizeof(mode)) == ESP_OK;
#endif
}

static void ramp_start(pip_t p, uint8_t to, uint32_t ms) {
  ramp_t *r = &s_ramp[p];
  if (r->to == to && r->ms == ms) return;
  r->from = r->cur;
  r->to = to;
  r->t0 = kybos_millis();
  r->ms = ms;
}

void pip_fade(pip_t p, uint8_t to, uint32_t ms) {
  uint8_t code = (uint8_t)(((uint32_t)to * PIP_SCALE[p] + 127u) / 255u);
  s_ramp[p].want = code;
  if (!s_held) ramp_start(p, code, ms < RAMP_MS ? RAMP_MS : ms);
}

void pip_write(pip_t p, uint8_t b) { pip_fade(p, b, RAMP_MS); }

void pips_tick(uint32_t now_ms) {
  uint8_t buf[9] = {REG_AUTO_INC | REG_IREF8};
  for (int p = 0; p < PIP_COUNT; p++) {
    ramp_t *r = &s_ramp[p];
    uint32_t e = now_ms - r->t0;
    if ((int32_t)e < 0) e = 0;
    r->cur = e >= r->ms ? r->to
                        : (uint8_t)(r->from + ((int32_t)r->to - r->from) * (int32_t)e / (int32_t)r->ms);
    buf[1 + PIP_OUT[p] - FIRST_OUT] = r->cur;
  }
  if (!s_present || memcmp(buf + 1, s_sent, sizeof(s_sent)) == 0) return;
  if (pca_write(buf, sizeof(buf)) == ESP_OK) {
    memcpy(s_sent, buf + 1, sizeof(s_sent));
  } else {
    s_present = false;
    ESP_LOGE(TAG, "LED driver stopped answering");
  }
}

void pips_hold(bool hold) {
#ifdef KYBOS_DARK
  hold = true;
#endif
  if (hold == s_held) return;
  s_held = hold;
  for (int p = 0; p < PIP_COUNT; p++)
    ramp_start((pip_t)p, hold ? 0 : s_ramp[p].want, RELEASE_MS);
}

bool pips_held(void) { return s_held; }

static void run_for(uint32_t ms) {
  uint32_t t0 = kybos_millis();
  while ((uint32_t)(kybos_millis() - t0) < ms) {
    pips_tick(kybos_millis());
    vTaskDelay(1);
  }
}

void pips_lamp_test(void) {
#ifdef KYBOS_DARK
  return;
#endif
  const uint8_t clear[] = {REG_MODE2, MODE2_CLRERR};
  uint8_t reg = REG_AUTO_INC | REG_EFLAG2, flags[2] = {0};

  if (!s_present) pca_setup();
  for (int p = 0; p < PIP_COUNT; p++) ramp_start((pip_t)p, PIP_SCALE[p], RAMP_MS);
  run_for(30);
  if (s_present && pca_write(clear, sizeof(clear)) == ESP_OK) {
    run_for(5);
    if (i2c_master_transmit_receive(s_dev, &reg, 1, flags, 2, PCA_TIMEOUT_MS) == ESP_OK) {
      s_open = s_short = 0;
      for (int p = 0; p < PIP_COUNT; p++) {
        int ch = PIP_OUT[p] - FIRST_OUT;
        uint8_t err = (flags[ch / 4] >> (2 * (ch % 4))) & 3u;
        if (err & 2u) s_open |= (uint8_t)(1u << p);
        // The driver calls a pin above 2.85 V shorted. A healthy red LED drops
        // about 2 V from the 5 V rail and trips that, so red is not judged.
        if ((err & 1u) && p != PIP_ROLL0) s_short |= (uint8_t)(1u << p);
      }
    }
  }
  for (int p = 0; p < PIP_COUNT; p++)
    ramp_start((pip_t)p, s_held ? 0 : s_ramp[p].want, RAMP_MS);
  run_for(15);
}

bool pips_present(void) { return s_present; }
uint8_t pips_open_mask(void) { return s_open; }
uint8_t pips_short_mask(void) { return s_short; }

void pips_init(void) {
  i2c_master_bus_config_t bus_cfg = {
      .i2c_port = I2C_NUM_0,
      .sda_io_num = I2C_SDA_PIN,
      .scl_io_num = I2C_SCL_PIN,
      .clk_source = I2C_CLK_SRC_DEFAULT,
      .glitch_ignore_cnt = 7,
  };
  i2c_master_bus_handle_t bus;
  ESP_ERROR_CHECK(i2c_new_master_bus(&bus_cfg, &bus));
  i2c_device_config_t dev_cfg = {
      .dev_addr_length = I2C_ADDR_BIT_LEN_7,
      .device_address = PCA_ADDR,
      .scl_speed_hz = PCA_I2C_HZ,
  };
  ESP_ERROR_CHECK(i2c_master_bus_add_device(bus, &dev_cfg, &s_dev));
  vTaskDelay(pdMS_TO_TICKS(10));     // the 5 V rail and the driver start up
  pca_setup();
  if (!s_present) ESP_LOGE(TAG, "no LED driver at 0x%02x", PCA_ADDR);
#ifdef KYBOS_DARK
  pips_hold(true);
#else
  pips_lamp_test();
#endif
}

#endif  // KYBOS_REV_B
