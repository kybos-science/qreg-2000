// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0

#include "kybos_piezo.h"

#ifdef KYBOS_REV_B

#include "driver/gpio.h"
#include "driver/ledc.h"
#include "kybos_time.h"

#define MODE LEDC_LOW_SPEED_MODE
#define TIMER LEDC_TIMER_0
#define CH_A LEDC_CHANNEL_0
#define CH_B LEDC_CHANNEL_1
#define HALF 512                     // half of the 10-bit period

typedef struct { uint16_t hz, ms; } note_t;   // hz 0 = rest, ms 0 = end

// The element resonates near 4 kHz.
static const note_t SOUNDS[][4] = {
    [SOUND_ROLL0] = {{4000, 60}, {2700, 120}},
    [SOUND_ROLL1] = {{2700, 60}, {4000, 120}},
    [SOUND_PAIRING] = {{4000, 50}, {0, 60}, {4000, 50}},
    [SOUND_TEST] = {{2700, 120}, {3400, 120}, {4000, 250}},
};

static const note_t *s_note;
static int s_left;
static bool s_forced;
static uint32_t s_until;

static void silence(void) {
  ledc_stop(MODE, CH_A, 0);          // both ends low: no DC across the element
  ledc_stop(MODE, CH_B, 0);
}

// Antiphase halves. Each is one tick short of 50% so B's high time ends
// inside the period.
static void tone(uint32_t hz) {
  if (hz == 0) { silence(); return; }
  ledc_set_freq(MODE, TIMER, hz);
  ledc_set_duty_with_hpoint(MODE, CH_A, HALF - 1, 0);
  ledc_set_duty_with_hpoint(MODE, CH_B, HALF - 1, HALF);
  ledc_update_duty(MODE, CH_A);
  ledc_update_duty(MODE, CH_B);
}

void kybos_piezo_init(void) {
  ledc_timer_config_t t = {
      .speed_mode = MODE,
      .duty_resolution = LEDC_TIMER_10_BIT,
      .timer_num = TIMER,
      .freq_hz = 4000,
      .clk_cfg = LEDC_USE_XTAL_CLK,
  };
  ESP_ERROR_CHECK(ledc_timer_config(&t));
  static const int pins[2] = {PIEZO_A_PIN, PIEZO_B_PIN};
  for (int i = 0; i < 2; i++) {
    ledc_channel_config_t c = {
        .gpio_num = pins[i], .speed_mode = MODE, .channel = (ledc_channel_t)i,
        .timer_sel = TIMER, .duty = 0, .hpoint = 0,
    };
    ESP_ERROR_CHECK(ledc_channel_config(&c));
    ESP_ERROR_CHECK(gpio_set_drive_capability(pins[i], GPIO_DRIVE_CAP_0));
  }
  silence();
}

static void start(sound_t s, bool forced) {
  s_note = SOUNDS[s];
  s_left = (int)(sizeof(SOUNDS[s]) / sizeof(note_t));
  s_forced = forced;
  s_until = kybos_millis() + s_note->ms;
  tone(s_note->hz);
}

void kybos_piezo_play(sound_t s) {
  if (!kybos_acquiring()) start(s, false);
}

void kybos_piezo_test(void) { start(SOUND_TEST, true); }

void kybos_piezo_stop(void) {
  if (s_note == NULL) return;
  silence();
  s_note = NULL;
}

void kybos_piezo_tick(uint32_t now_ms) {
  if (s_note == NULL) return;
  if (!s_forced && kybos_acquiring()) { kybos_piezo_stop(); return; }
  if ((int32_t)(now_ms - s_until) < 0) return;
  s_note++;
  if (--s_left == 0 || s_note->ms == 0) { kybos_piezo_stop(); return; }
  s_until = now_ms + s_note->ms;
  tone(s_note->hz);
}

bool kybos_piezo_busy(void) { return s_note != NULL; }

#endif  // KYBOS_REV_B
