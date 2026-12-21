// SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
// SPDX-License-Identifier: Apache-2.0
//
// NimBLE GATT server for the Kybos QREG.
//
// Why NimBLE and not Bluedroid (which is what the Arduino BLEDevice wraps):
// NimBLE is roughly a third of the flash and heap for a peripheral-only role,
// and — the reason that actually mattered here — its GAP event callbacks are
// reliable. The Arduino build could not trust BLEServerCallbacks on the C6 and
// polled getConnectedCount() from loop() every pass instead. Here the
// connection state is set from the event handler and is correct by
// construction; nothing polls.
//
// Everything the host sees is unchanged: same service and characteristic
// UUIDs, same [seq_lo, seq_hi, payload...] frame layout, same one-byte command
// set on CTRL, same status JSON on STAT.

#include "kybos_ble.h"

#include <string.h>

#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "host/ble_hs.h"
#include "host/util/util.h"
#include "nimble/nimble_port.h"
#include "nimble/nimble_port_freertos.h"
#include "services/gap/ble_svc_gap.h"
#include "services/gatt/ble_svc_gatt.h"

static const char *TAG = "kybos-ble";
static const char *DEVICE_NAME = "Kybos QREG";

// 128-bit UUIDs 51b1000X-8e4e-4b8a-9e0b-2a1d3c6f9d42.
// NimBLE stores 128-bit UUIDs little-endian, i.e. the textual form read
// right-to-left, so the variable nibble sits at index 12 rather than index 3.
#define KYBOS_UUID128(x)                                                      \
  BLE_UUID128_INIT(0x42, 0x9d, 0x6f, 0x3c, 0x1d, 0x2a, 0x0b, 0x9e, 0x8a,       \
                   0x4b, 0x4e, 0x8e, (x), 0x00, 0xb1, 0x51)

static const ble_uuid128_t SVC_UUID = KYBOS_UUID128(0x01);
static const ble_uuid128_t DATA_UUID = KYBOS_UUID128(0x02);
static const ble_uuid128_t CTRL_UUID = KYBOS_UUID128(0x03);
static const ble_uuid128_t STAT_UUID = KYBOS_UUID128(0x04);

static uint8_t s_addr_type;
static uint16_t s_data_handle;      // DATA value attribute, for notifications

// Written on the NimBLE host task, read from the main task. Volatile so the
// reads cannot be hoisted out of the main loop.
static volatile uint16_t s_conn_handle = BLE_HS_CONN_HANDLE_NONE;
static volatile bool s_started;
static volatile bool s_subscribed;  // central has written the DATA CCCD

// Status JSON served by the STAT read handler. Written by the sampler task and
// read by the NimBLE host task, so it is double-buffered behind a flag rather
// than locked: a reader either sees the previous complete JSON or the new one,
// never a half-written one. (One writer, one reader, no partial publish.)
static char s_status[2][512];
static volatile uint8_t s_status_live;

static int gap_event(struct ble_gap_event *event, void *arg);

// ---------------------------------------------------------------- GATT --

static int data_access(uint16_t conn, uint16_t attr, struct ble_gatt_access_ctxt *ctxt,
                       void *arg) {
  // Notify-only: a read here is legal per spec but carries nothing meaningful.
  (void)conn; (void)attr; (void)ctxt; (void)arg;
  return 0;
}

static int ctrl_access(uint16_t conn, uint16_t attr, struct ble_gatt_access_ctxt *ctxt,
                       void *arg) {
  (void)conn; (void)attr; (void)arg;
  if (ctxt->op != BLE_GATT_ACCESS_OP_WRITE_CHR) return BLE_ATT_ERR_UNLIKELY;
  // The write may arrive as a chain of mbufs; walk them all, one byte one
  // command, exactly like the Arduino CtrlCB did over the String value.
  for (const struct os_mbuf *om = ctxt->om; om != NULL; om = SLIST_NEXT(om, om_next)) {
    for (uint16_t i = 0; i < om->om_len; i++) kybos_handle_command((char)om->om_data[i]);
  }
  return 0;
}

static int stat_access(uint16_t conn, uint16_t attr, struct ble_gatt_access_ctxt *ctxt,
                       void *arg) {
  (void)conn; (void)attr; (void)arg;
  if (ctxt->op != BLE_GATT_ACCESS_OP_READ_CHR) return BLE_ATT_ERR_UNLIKELY;
  const char *json = s_status[s_status_live];
  int rc = os_mbuf_append(ctxt->om, json, (uint16_t)strlen(json));
  return rc == 0 ? 0 : BLE_ATT_ERR_INSUFFICIENT_RES;
}

static const struct ble_gatt_chr_def CHARS[] = {
    {
        .uuid = &DATA_UUID.u,
        .access_cb = data_access,
        .flags = BLE_GATT_CHR_F_NOTIFY,
        .val_handle = &s_data_handle,
    },
    {
        .uuid = &CTRL_UUID.u,
        .access_cb = ctrl_access,
        .flags = BLE_GATT_CHR_F_WRITE | BLE_GATT_CHR_F_WRITE_NO_RSP,
    },
    {
        .uuid = &STAT_UUID.u,
        .access_cb = stat_access,
        .flags = BLE_GATT_CHR_F_READ,
    },
    {0},
};

static const struct ble_gatt_svc_def SERVICES[] = {
    {
        .type = BLE_GATT_SVC_TYPE_PRIMARY,
        .uuid = &SVC_UUID.u,
        .characteristics = CHARS,
    },
    {0},
};

// ----------------------------------------------------------------- GAP --

void kybos_ble_advertise(void) {
  if (!s_started || ble_gap_adv_active()) return;

  // The 31-byte advertising payload will not hold flags (3) + a 128-bit
  // service UUID (18) + the name (12) at once, so the name goes in the
  // advertisement and the UUID in the scan response. host/capture.py matches
  // on either, and CoreBluetooth merges the two before bleak sees them.
  struct ble_hs_adv_fields adv = {0};
  adv.flags = BLE_HS_ADV_F_DISC_GEN | BLE_HS_ADV_F_BREDR_UNSUP;
  adv.name = (const uint8_t *)DEVICE_NAME;
  adv.name_len = (uint8_t)strlen(DEVICE_NAME);
  adv.name_is_complete = 1;
  adv.tx_pwr_lvl_is_present = 1;
  adv.tx_pwr_lvl = BLE_HS_ADV_TX_PWR_LVL_AUTO;
  int rc = ble_gap_adv_set_fields(&adv);
  if (rc != 0) { ESP_LOGE(TAG, "adv_set_fields %d", rc); return; }

  struct ble_hs_adv_fields rsp = {0};
  rsp.uuids128 = (ble_uuid128_t *)&SVC_UUID;
  rsp.num_uuids128 = 1;
  rsp.uuids128_is_complete = 1;
  rc = ble_gap_adv_rsp_set_fields(&rsp);
  if (rc != 0) { ESP_LOGE(TAG, "adv_rsp_set_fields %d", rc); return; }

  struct ble_gap_adv_params params = {
      .conn_mode = BLE_GAP_CONN_MODE_UND,
      .disc_mode = BLE_GAP_DISC_MODE_GEN,
  };
  rc = ble_gap_adv_start(s_addr_type, NULL, BLE_HS_FOREVER, &params, gap_event, NULL);
  if (rc != 0) ESP_LOGE(TAG, "adv_start %d", rc);
}

static int gap_event(struct ble_gap_event *event, void *arg) {
  (void)arg;
  switch (event->type) {
    case BLE_GAP_EVENT_CONNECT:
      // Only one central, ever. CONFIG_BT_NIMBLE_MAX_CONNECTIONS=1 makes the
      // stack refuse a second link, and NimBLE stops advertising the moment
      // this one is established, so a second central cannot even see the
      // device while one is attached. That is deliberate: the QREG produces
      // ONE stream of bits, and two centrals could only ever be given the same
      // bits twice or half each. See the exactly-once rule in kybos_qreg.c.
      if (event->connect.status == 0) {
        s_conn_handle = event->connect.conn_handle;
        s_subscribed = false;
      } else {
        kybos_ble_advertise();  // connection attempt failed; stay discoverable
      }
      break;

    case BLE_GAP_EVENT_DISCONNECT:
      s_conn_handle = BLE_HS_CONN_HANDLE_NONE;
      s_subscribed = false;
      kybos_ble_advertise();
      break;

    case BLE_GAP_EVENT_ADV_COMPLETE:
      kybos_ble_advertise();
      break;

    case BLE_GAP_EVENT_SUBSCRIBE:
      // Only start notifying once the central has actually subscribed to DATA.
      // Bluedroid + BLE2902 hid this behind setValue()/notify(); here it is
      // explicit, and it is why no notification is ever sent into the void.
      if (event->subscribe.attr_handle == s_data_handle) {
        s_subscribed = event->subscribe.cur_notify;
      }
      break;

    case BLE_GAP_EVENT_MTU:
      ESP_LOGI(TAG, "MTU %d", event->mtu.value);
      break;

    default:
      break;
  }
  return 0;
}

// ---------------------------------------------------------------- init --

static void on_sync(void) {
  ble_hs_util_ensure_addr(0);
  int rc = ble_hs_id_infer_auto(0, &s_addr_type);
  if (rc != 0) { ESP_LOGE(TAG, "infer_auto %d", rc); return; }
  kybos_ble_advertise();
}

static void on_reset(int reason) { ESP_LOGW(TAG, "stack reset, reason %d", reason); }

static void host_task(void *param) {
  (void)param;
  nimble_port_run();               // returns only when the stack is stopped
  nimble_port_freertos_deinit();
}

void kybos_ble_start(void) {
  if (s_started) return;

  esp_err_t err = nimble_port_init();
  if (err != ESP_OK) { ESP_LOGE(TAG, "nimble_port_init %s", esp_err_to_name(err)); return; }

  ble_hs_cfg.sync_cb = on_sync;
  ble_hs_cfg.reset_cb = on_reset;

  ble_svc_gap_init();
  ble_svc_gatt_init();

  int rc = ble_gatts_count_cfg(SERVICES);
  if (rc == 0) rc = ble_gatts_add_svcs(SERVICES);
  if (rc != 0) { ESP_LOGE(TAG, "gatts register %d", rc); return; }

  rc = ble_svc_gap_device_name_set(DEVICE_NAME);
  if (rc != 0) ESP_LOGW(TAG, "device_name_set %d", rc);

  // 247 to match the Arduino build's BLEDevice::setMTU(247); the 180-byte
  // payload in the sampler is sized against it.
  ble_att_set_preferred_mtu(247);

  s_started = true;
  nimble_port_freertos_init(host_task);   // advertising starts from on_sync
}

// -------------------------------------------------------------- public --

bool kybos_ble_started(void) { return s_started; }

bool kybos_ble_connected(void) { return s_conn_handle != BLE_HS_CONN_HANDLE_NONE; }

bool kybos_ble_consuming(void) {
  return s_conn_handle != BLE_HS_CONN_HANDLE_NONE && s_subscribed;
}

bool kybos_ble_notify(const uint8_t *data, size_t len) {
  if (!s_subscribed || s_conn_handle == BLE_HS_CONN_HANDLE_NONE) return false;
  struct os_mbuf *om = ble_hs_mbuf_from_flat(data, (uint16_t)len);
  if (om == NULL) return false;    // pool exhausted: drop, don't block the drain
  return ble_gatts_notify_custom(s_conn_handle, s_data_handle, om) == 0;
}

void kybos_ble_set_status(const char *json) {
  uint8_t next = s_status_live ^ 1u;
  strlcpy(s_status[next], json, sizeof(s_status[next]));
  s_status_live = next;
}
