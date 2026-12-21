// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0

#include "kybos_pips.h"

#ifdef KYBOS_REV_A

#include "driver/ledc.h"
#include "esp_err.h"

// ---------------------------------------------------------------- pips --
//
// All five pips run on LEDC PWM, 8-bit duty at 5 kHz, active-low (the duty is
// inverted at the write). Brightness is always expressed 0..255 "logical" and
// scaled per pip.

#define PIP_PWM_HZ 5000
#define PIP_PWM_RES LEDC_TIMER_8_BIT
#define PIP_MODE LEDC_LOW_SPEED_MODE     // the C6 has no high-speed LEDC

static const int PIP_GPIO[PIP_COUNT] = {
    LED_PIN, LED_ROLL0_PIN, LED_ROLL1_PIN, LED_NW_PIN, LED_SE_PIN,
};

// Per-pip brightness calibration — the LEDs differ in mcd and light-guide
// length, so each pip gets a 0..255 scale applied to every write (255 = full
// drive). DEFAULTS ARE FIRST-BUILD GUESSES: tune on the first assembled board
// by eye — bring all five up together and trim until the face reads uniform at
// arm's length. Whites are usually the offenders (start low); red tends to run
// hot for its mcd rating.
static uint8_t s_pip_scale[PIP_COUNT] = {
    [PIP_STATUS] = 180,   // blue centre
    [PIP_ROLL0] = 140,    // red SW
    [PIP_ROLL1] = 200,    // emerald NE
    [PIP_NW] = 90,        // white NW
    [PIP_SE] = 90,        // white SE
};

// Active-low duty for a logical 0..255 brightness on one pip.
//
// PIP_OFF_DUTY is 256, not 255. At 8-bit resolution LEDC treats 2^res as
// "constant high" and 255 as "high for 255/256 of every period" — so a duty of
// 255 leaves an active-low LED lit for 1/256 of each cycle, which on the
// emerald and blue pips is a visible glow through the light guide in a dark
// room. Arduino's ledcWrite() promoted a max-scale duty to max+1 internally
// (esp32-hal-ledc.c), which is why the sketch's ledcWrite(pin, 255) really was
// dark; the IDF driver does no such promotion, so we do it here.
#define PIP_FULL_SCALE 256u

static inline uint32_t pip_duty(pip_t p, uint8_t b) {
  uint32_t d = 255u - ((uint32_t)b * s_pip_scale[p]) / 255u;
  return d == 255u ? PIP_FULL_SCALE : d;
}

void pip_write(pip_t p, uint8_t b) {
  ledc_set_duty(PIP_MODE, (ledc_channel_t)p, pip_duty(p, b));
  ledc_update_duty(PIP_MODE, (ledc_channel_t)p);
}

// Hardware fade to a logical brightness over ms. Non-blocking: LEDC walks the
// duty in hardware and we schedule the next segment when it lands.
// No fade in this firmware targets full-off (STATUS_CYCLE_B bottoms out at the
// trough, never 0), so the PIP_FULL_SCALE promotion above cannot apply here —
// and must not, since the fade hardware walks a duty range rather than latching
// a constant level.
void pip_fade(pip_t p, uint8_t to, uint32_t ms) {
  ledc_set_fade_with_time(PIP_MODE, (ledc_channel_t)p, pip_duty(p, to), (int)ms);
  ledc_fade_start(PIP_MODE, (ledc_channel_t)p, LEDC_FADE_NO_WAIT);
}

void pips_init(void) {
  ledc_timer_config_t timer = {
      .speed_mode = PIP_MODE,
      .duty_resolution = PIP_PWM_RES,
      .timer_num = LEDC_TIMER_0,
      .freq_hz = PIP_PWM_HZ,
      .clk_cfg = LEDC_AUTO_CLK,
  };
  ESP_ERROR_CHECK(ledc_timer_config(&timer));
  for (int p = 0; p < PIP_COUNT; p++) {
    ledc_channel_config_t ch = {
        .gpio_num = PIP_GPIO[p],
        .speed_mode = PIP_MODE,
        .channel = (ledc_channel_t)p,
        .timer_sel = LEDC_TIMER_0,
        .duty = PIP_FULL_SCALE,    // all off (active low) until the UI runs
        .hpoint = 0,
    };
    ESP_ERROR_CHECK(ledc_channel_config(&ch));
  }
  ESP_ERROR_CHECK(ledc_fade_func_install(0));
}

void pips_tick(uint32_t now_ms) { (void)now_ms; }

#endif  // KYBOS_REV_A
