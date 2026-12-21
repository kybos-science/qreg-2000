// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0

#include "kybos_hv.h"

#ifdef KYBOS_PRODUCT_BOARD

#include "driver/gpio.h"
#include "kybos_time.h"

static bool s_on;

#ifdef KYBOS_REV_B

#include "driver/mcpwm_prelude.h"
#include "driver/pulse_cnt.h"
#include "esp_log.h"
#include "esp_rom_sys.h"
#include "clk_ctrl_os.h"
#include "soc/pcr_struct.h"

static const char *TAG = "kybos-hv";

// RC_FAST / 27, an odd period split 13 high / 14 low.
#define PUMP_PERIOD_TICKS 27
#define PUMP_HIGH_TICKS 13

// The SDK driver offers MCPWM only the PLL and the crystal. The clock mux has a
// third input, FOSC (= RC_FAST), at this selector value (pcr_struct.h,
// pwm_clkm_sel). A crystal-derived pump clock parks a harmonic against the
// sampler; the RC oscillator's drift is what prevents that.
#define PCR_PWM_CLKM_SEL_FOSC 3

// Output impedance 159k into C19 + C1 (9.4 uF) is a 1.5 s time constant.
#define HV_SETTLE_MS 8000u

static mcpwm_timer_handle_t s_timer;
static mcpwm_gen_handle_t s_gen[2];
static uint32_t s_on_ms, s_pump_hz;

static void measure_pump(void) {
  pcnt_unit_config_t unit_cfg = {.low_limit = -1, .high_limit = 32767};
  pcnt_unit_handle_t unit = NULL;
  pcnt_channel_handle_t chan = NULL;
  pcnt_chan_config_t chan_cfg = {.edge_gpio_num = PUMP_A_PIN, .level_gpio_num = -1};
  int count = 0;
  int64_t t0, t1;

  s_pump_hz = 0;
  if (pcnt_new_unit(&unit_cfg, &unit) != ESP_OK) return;
  if (pcnt_new_channel(unit, &chan_cfg, &chan) == ESP_OK) {
    pcnt_channel_set_edge_action(chan, PCNT_CHANNEL_EDGE_ACTION_INCREASE,
                                 PCNT_CHANNEL_EDGE_ACTION_HOLD);
    pcnt_unit_enable(unit);
    pcnt_unit_clear_count(unit);
    t0 = esp_timer_get_time();
    pcnt_unit_start(unit);
    esp_rom_delay_us(20000);
    pcnt_unit_stop(unit);
    t1 = esp_timer_get_time();
    pcnt_unit_get_count(unit, &count);
    pcnt_unit_disable(unit);
    pcnt_del_channel(chan);
    s_pump_hz = (uint32_t)(((int64_t)count * 1000000) / (t1 - t0));
  }
  pcnt_del_unit(unit);
  ESP_LOGI(TAG, "pump clock %lu Hz", (unsigned long)s_pump_hz);
}

static void pump_pads(void) {
  static const int pins[2] = {PUMP_A_PIN, PUMP_B_PIN};
  for (int i = 0; i < 2; i++) {
    // Weakest drive: the slow edge replaces a series damping resistor.
    ESP_ERROR_CHECK(gpio_set_drive_capability(pins[i], GPIO_DRIVE_CAP_0));
    ESP_ERROR_CHECK(gpio_set_pull_mode(pins[i], GPIO_FLOATING));
  }
}

void kybos_hv_init(void) {
  // The LM2775 also feeds +5VA, the comparators' supply. It stays on.
  gpio_config_t en = {.pin_bit_mask = 1ULL << UI_PUMP_EN_PIN, .mode = GPIO_MODE_OUTPUT};
  gpio_set_level(UI_PUMP_EN_PIN, 1);
  ESP_ERROR_CHECK(gpio_config(&en));

  periph_rtc_dig_clk8m_enable();

  // 40 MHz makes both of the driver's prescalers 1, so the timer ticks at
  // whatever the clock mux selects.
  mcpwm_timer_config_t tcfg = {
      .group_id = 0,
      .clk_src = MCPWM_TIMER_CLK_SRC_XTAL,
      .resolution_hz = 40000000,
      .count_mode = MCPWM_TIMER_COUNT_MODE_UP,
      .period_ticks = PUMP_PERIOD_TICKS,
  };
  ESP_ERROR_CHECK(mcpwm_new_timer(&tcfg, &s_timer));

  mcpwm_oper_handle_t oper;
  mcpwm_operator_config_t ocfg = {.group_id = 0};
  ESP_ERROR_CHECK(mcpwm_new_operator(&ocfg, &oper));
  ESP_ERROR_CHECK(mcpwm_operator_connect_timer(oper, s_timer));

  mcpwm_cmpr_handle_t cmpr;
  mcpwm_comparator_config_t ccfg = {.flags.update_cmp_on_tez = true};
  ESP_ERROR_CHECK(mcpwm_new_comparator(oper, &ccfg, &cmpr));
  ESP_ERROR_CHECK(mcpwm_comparator_set_compare_value(cmpr, PUMP_HIGH_TICKS));

  static const int pins[2] = {PUMP_A_PIN, PUMP_B_PIN};
  for (int i = 0; i < 2; i++) {
    mcpwm_generator_config_t gcfg = {.gen_gpio_num = pins[i]};
    ESP_ERROR_CHECK(mcpwm_new_generator(oper, &gcfg, &s_gen[i]));
    ESP_ERROR_CHECK(mcpwm_generator_set_force_level(s_gen[i], 0, true));
    mcpwm_generator_action_t start = i == 0 ? MCPWM_GEN_ACTION_HIGH : MCPWM_GEN_ACTION_LOW;
    mcpwm_generator_action_t mid = i == 0 ? MCPWM_GEN_ACTION_LOW : MCPWM_GEN_ACTION_HIGH;
    ESP_ERROR_CHECK(mcpwm_generator_set_action_on_timer_event(
        s_gen[i], MCPWM_GEN_TIMER_EVENT_ACTION(MCPWM_TIMER_DIRECTION_UP,
                                               MCPWM_TIMER_EVENT_EMPTY, start)));
    ESP_ERROR_CHECK(mcpwm_generator_set_action_on_compare_event(
        s_gen[i], MCPWM_GEN_COMPARE_EVENT_ACTION(MCPWM_TIMER_DIRECTION_UP, cmpr, mid)));
  }
  pump_pads();

  PCR.pwm_clk_conf.pwm_clkm_sel = PCR_PWM_CLKM_SEL_FOSC;

  ESP_ERROR_CHECK(mcpwm_timer_enable(s_timer));
  kybos_hv_set(true);
  measure_pump();
  pump_pads();                       // the counter driver enables a pull-up
}

void kybos_hv_set(bool on) {
  if (on == s_on) return;
  s_on = on;
  if (on) {
    s_on_ms = kybos_millis();
    ESP_ERROR_CHECK(mcpwm_timer_start_stop(s_timer, MCPWM_TIMER_START_NO_STOP));
    for (int i = 0; i < 2; i++)
      ESP_ERROR_CHECK(mcpwm_generator_set_force_level(s_gen[i], -1, true));
  } else {
    for (int i = 0; i < 2; i++)
      ESP_ERROR_CHECK(mcpwm_generator_set_force_level(s_gen[i], 0, true));
    ESP_ERROR_CHECK(mcpwm_timer_start_stop(s_timer, MCPWM_TIMER_STOP_EMPTY));
  }
}

bool kybos_hv_settled(uint32_t now_ms) {
  return !s_on || (uint32_t)(now_ms - s_on_ms) >= HV_SETTLE_MS;
}

uint32_t kybos_hv_pump_hz(void) { return s_on ? s_pump_hz : 0; }

#else  // rev A

void kybos_hv_init(void) {
  gpio_config_t hv = {
      .pin_bit_mask = 1ULL << HV_EN_PIN,
      .mode = GPIO_MODE_OUTPUT,
      .pull_up_en = GPIO_PULLUP_DISABLE,
      .pull_down_en = GPIO_PULLDOWN_DISABLE,
      .intr_type = GPIO_INTR_DISABLE,
  };
  ESP_ERROR_CHECK(gpio_config(&hv));
  kybos_hv_set(true);
}

void kybos_hv_set(bool on) {
  s_on = on;
  gpio_set_level(HV_EN_PIN, on ? 1 : 0);
}

bool kybos_hv_settled(uint32_t now_ms) { (void)now_ms; return true; }
uint32_t kybos_hv_pump_hz(void) { return 0; }

#endif

bool kybos_hv_on(void) { return s_on; }

#endif  // KYBOS_PRODUCT_BOARD
