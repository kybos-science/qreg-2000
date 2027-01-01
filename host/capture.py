# SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
# SPDX-License-Identifier: Apache-2.0
"""Capture conditioned entropy from the Kybos QREG over USB serial or BLE.

Works with firmware/kybos_qreg_idf (the dual-transport firmware).
Both transports
deliver the same conditioned byte stream; BLE frames carry sequence numbers so
dropped notifications are detected and reported, never silently missing.

Examples:

  # USB capture, 500 kB at the current sample rate:
  uv run host/capture.py -t usb -n 500000 -o captures/usb_20k.bin

  # USB capture at 100 kHz sampling:
  uv run host/capture.py -t usb -n 500000 --rate 100000 -o captures/usb_100k.bin

  # BLE capture (if the radio is off, capture.py wakes it via USB first when
  # a serial port is present; for untethered use set BLE_ON_BOOT in firmware):
  uv run host/capture.py -t ble -n 500000 -o captures/ble_20k.bin

  # Sample-rate sweep — one file per rate, summary table at the end:
  uv run host/capture.py -t usb --sweep 20000,40000,60000,80000,100000 -n 125000

  # Just print the device status JSON:
  uv run host/capture.py -t usb --status
  uv run host/capture.py -t ble --status

Default outputs land in <repo>/captures/ regardless of the current working
directory; an explicit -o/--prefix path is used as given (relative to cwd).

Comparison workflow (USB-vs-BLE entropy):
  1. Power-cycle the board (radio silent), capture the USB baseline.
  2. Same session length over BLE ('w' gets sent for you).
  3. uv run host/validate.py --file captures/usb_20k.bin --file captures/ble_20k.bin

(Or skip this file entirely: host/validate.py captures AND tests in one go.)
"""

import argparse
import asyncio
import json
import os
import sys
import time

import serial as pyserial
from serial.tools import list_ports
from tqdm import tqdm

SVC_UUID = "51b10001-8e4e-4b8a-9e0b-2a1d3c6f9d42"
DATA_UUID = "51b10002-8e4e-4b8a-9e0b-2a1d3c6f9d42"
CTRL_UUID = "51b10003-8e4e-4b8a-9e0b-2a1d3c6f9d42"
STAT_UUID = "51b10004-8e4e-4b8a-9e0b-2a1d3c6f9d42"

RATE_CMDS = {20000: b"2", 40000: b"4", 60000: b"6", 80000: b"8", 100000: b"0",
             # Experimental, uncharacterised — see the firmware command table.
             # 300 kHz+ removed: saturates the ISR and hangs the device.
             150000: b"A", 200000: b"B"}
ESPRESSIF_VID = 0x303A
SETTLE_S = 1.5  # discard window after a rate change / connect

# Default outputs go to <repo>/captures/ no matter where this is run from.
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAPTURES_DIR = os.path.join(REPO_ROOT, "captures")


def espressif_ports() -> list[str]:
    """Serial ports of ESP32 boards. Other USB devices also show up as usbmodem."""
    return sorted(p.device for p in list_ports.comports() if p.vid == ESPRESSIF_VID)


def find_port(port: str) -> str:
    if port != "auto":
        return port
    candidates = espressif_ports()
    if not candidates:
        sys.exit("no ESP32 board found on USB — is it plugged in with a data cable?")
    if len(candidates) > 1:
        print(f"multiple ports, using {candidates[0]} (override with --port)", file=sys.stderr)
    return candidates[0]


def _find_json(raw: bytes) -> dict | None:
    """Last parseable {...} in a buffer that may also hold random binary."""
    i = raw.rfind(b'{"')
    while i != -1:
        j = raw.find(b"}", i)
        if j != -1:
            try:
                return json.loads(raw[i : j + 1])
            except (ValueError, UnicodeDecodeError):
                pass
        i = raw.rfind(b'{"', 0, i)
    return None


def read_status_line(ser: pyserial.Serial) -> dict:
    """Send 's' (pauses stream, prints one JSON line), parse it, resume."""
    raw = bytearray()
    for _ in range(3):
        ser.write(b"s")
        ser.flush()
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            time.sleep(0.15)
            raw += ser.read(ser.in_waiting)
            status = _find_json(bytes(raw))
            if status is not None:
                ser.write(b"r")
                # Closing the port discards unsent bytes, and a lost 'r' leaves
                # the stream paused on every transport.
                ser.flush()
                return status
    tail = bytes(raw[-300:]).decode("latin-1")
    printable = "".join(ch if ch.isprintable() else "." for ch in tail)
    sys.exit(f"no status JSON after 3 tries ({len(raw)} bytes read).\n"
             f"tail (printable chars): {printable}\n"
             "If you see boot/crash text above, the firmware rebooted — the "
             "backtrace is on the UART0 console, not on USB.")


def capture_usb(port: str, n: int, rate: int | None, out: str, *,
                read_timeout: float | None = None, exclusive: bool = False) -> float:
    ser = pyserial.Serial(find_port(port), 115200, timeout=1)
    try:
        if rate:
            ser.write(RATE_CMDS[rate])
        ser.write(b"r")
        time.sleep(SETTLE_S)
        ser.reset_input_buffer()
        got = bytearray()
        t0 = time.monotonic()
        with tqdm(total=n, unit="B", unit_scale=True, desc=f"usb {out}") as bar:
            while len(got) < n:
                if read_timeout is not None and time.monotonic() - t0 >= read_timeout:
                    raise TimeoutError("USB draw did not complete before the read deadline")
                chunk = ser.read(min(4096, n - len(got)))
                if chunk:
                    got.extend(chunk)
                    bar.update(len(chunk))
        rate_bps = len(got) / (time.monotonic() - t0)
        status = read_status_line(ser)
    finally:
        ser.close()
    with open(out, "xb" if exclusive else "wb") as f:
        f.write(got[:n])
    print(f"  wrote {n} bytes -> {out}  ({rate_bps:.0f} B/s)")
    print(f"  device status: {json.dumps(status)}")
    return rate_bps


def wake_ble_via_usb(port: str) -> None:
    """If the board is also on USB with the radio off, send 'w' to start BLE."""
    candidates = espressif_ports() if port == "auto" else [port]
    if not candidates:
        print("no USB port found — assuming the device is already advertising "
              "(BLE_ON_BOOT or a previous 'w')")
        return
    ser = pyserial.Serial(candidates[0], 115200, timeout=1)
    try:
        ser.write(b"w")
        ser.flush()
        time.sleep(2.0)
        state = read_status_line(ser).get("ble", "?")
        print(f"  device ble state after 'w': {state}")
        if state == "off":
            sys.exit("device did not start BLE after 'w' — watch the UART0 "
                     "console for a crash/reboot when sending 'w'")
    finally:
        ser.close()
    time.sleep(1.0)


async def ble_connect(name: str, disconnected_callback=None):
    from bleak import BleakClient, BleakScanner

    def match(device, ad):
        uuids = [u.lower() for u in (ad.service_uuids or [])]
        return SVC_UUID in uuids or (device.name or "") == name

    device = await BleakScanner.find_device_by_filter(match, timeout=15)
    if device is None:
        sys.exit(
            f"no BLE device advertising {SVC_UUID} (name {name!r}) found.\n"
            "If the device reports state 'advertising' above, this is almost "
            "always the Mac's side:\n"
            "  - System Settings -> Privacy & Security -> Bluetooth: allow your "
            "terminal app (grant the popup if one appears, then rerun)\n"
            "  - check Bluetooth is turned on on the Mac"
        )
    client = BleakClient(device, disconnected_callback=disconnected_callback)
    await client.connect()
    return client


async def capture_ble_async(name: str, n: int, rate: int | None, out: str) -> float:
    disconnected = asyncio.Event()
    client = await ble_connect(name, lambda _: disconnected.set())
    try:
        mtu = client.mtu_size
    except Exception:
        mtu = "?"
    print(f"  connected (MTU {mtu})")
    got = bytearray()
    expected_seq = None
    lost_frames = 0
    notif_count = 0
    settled_at: float | None = None
    last_data = time.monotonic()
    bar = tqdm(total=n, unit="B", unit_scale=True, desc=f"ble {out}")

    def on_notify(_, data: bytearray):
        nonlocal expected_seq, lost_frames, settled_at, notif_count, last_data
        notif_count += 1
        last_data = time.monotonic()
        seq = data[0] | (data[1] << 8)
        if expected_seq is not None and seq != expected_seq:
            lost_frames += (seq - expected_seq) & 0xFFFF
        expected_seq = (seq + 1) & 0xFFFF
        if settled_at is None or time.monotonic() < settled_at:
            return  # still inside the settle window
        room = n - len(got)
        take = data[2 : 2 + room]
        got.extend(take)
        bar.update(len(take))

    async def diagnose(reason: str):
        try:
            status = (await client.read_gatt_char(STAT_UUID)).decode()
        except Exception as e:
            status = f"(status read failed: {e!r})"
        bar.close()
        sys.exit(
            f"\n{reason}: {notif_count} notification(s) received, "
            f"{len(got)} bytes kept.\ndevice status: {status}\n"
            "If notifications are 0 but the status read works, the link is "
            "alive and the firmware isn't notifying — try subscribing to the "
            "data characteristic with a BLE app (LightBlue/nRF Connect) to "
            "confirm, then report back."
        )

    try:
        await client.start_notify(DATA_UUID, on_notify)
        if rate:
            await client.write_gatt_char(CTRL_UUID, RATE_CMDS[rate], response=False)
        settled_at = time.monotonic() + SETTLE_S
        t0 = settled_at
        while len(got) < n:
            await asyncio.sleep(0.1)
            if disconnected.is_set():
                bar.close()
                sys.exit(f"\nBLE disconnected mid-capture after {notif_count} "
                         f"notification(s), {len(got)} bytes — rerun to retry; "
                         "if it repeats, the firmware side is dropping the link "
                         "(watch the serial monitor during a BLE session).")
            if time.monotonic() - last_data > 10:
                await diagnose("no notifications for 10 s")
        rate_bps = n / (time.monotonic() - t0)
        await client.stop_notify(DATA_UUID)
        status = (await client.read_gatt_char(STAT_UUID)).decode()
    finally:
        bar.close()
        if client.is_connected:
            await client.disconnect()

    with open(out, "wb") as f:
        f.write(got[:n])
    print(f"  wrote {n} bytes -> {out}  ({rate_bps:.0f} B/s, "
          f"{lost_frames} lost frame(s))")
    print(f"  device status: {status}")
    if lost_frames:
        print("  NOTE: lost frames mean missing bytes — fine for entropy tests, "
              "but rerun if you need a gap-free session")
    return rate_bps


async def status_ble_async(name: str) -> None:
    client = await ble_connect(name)
    try:
        print((await client.read_gatt_char(STAT_UUID)).decode())
    finally:
        await client.disconnect()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-t", "--transport", choices=["usb", "ble"], default="usb")
    p.add_argument("-n", "--bytes", type=int, default=500_000)
    p.add_argument("-o", "--out", default=None)
    p.add_argument("--rate", type=int, choices=sorted(RATE_CMDS), default=None,
                   help="set device sample rate before capturing")
    p.add_argument("--sweep", default=None,
                   help="comma-separated sample rates; captures one file per rate")
    p.add_argument("--prefix", default=os.path.join(CAPTURES_DIR, "sweep"),
                   help="output prefix for --sweep files")
    p.add_argument("--port", default="auto", help="serial port (usb transport)")
    p.add_argument("--name", default="Kybos QREG", help="BLE device name")
    p.add_argument("--status", action="store_true",
                   help="print device status JSON and exit")
    args = p.parse_args()

    if args.status:
        if args.transport == "usb":
            ser = pyserial.Serial(find_port(args.port), 115200, timeout=1)
            print(json.dumps(read_status_line(ser)))
            ser.close()
        else:
            asyncio.run(status_ble_async(args.name))
        return

    if args.transport == "ble":
        wake_ble_via_usb(args.port)

    def one_capture(rate: int | None, out: str) -> float:
        out_dir = os.path.dirname(os.path.abspath(out))
        os.makedirs(out_dir, exist_ok=True)
        if args.transport == "usb":
            return capture_usb(args.port, args.bytes, rate, out)
        return asyncio.run(capture_ble_async(args.name, args.bytes, rate, out))

    if args.sweep:
        rates = [int(r) for r in args.sweep.split(",")]
        bad = [r for r in rates if r not in RATE_CMDS]
        if bad:
            sys.exit(f"unsupported rate(s) {bad}; choose from {sorted(RATE_CMDS)}")
        results = []
        for rate in rates:
            out = f"{args.prefix}_{args.transport}_{rate // 1000}khz.bin"
            results.append((rate, out, one_capture(rate, out)))
        print(f"\nsweep summary ({args.transport}, {args.bytes} bytes each):")
        print(f"{'sample_hz':>10}  {'throughput':>12}  file")
        for rate, out, bps in results:
            print(f"{rate:>10}  {bps:>10.0f} B/s  {out}")
        print("\nnext: uv run host/validate.py --file <file>   for each file")
    else:
        out = args.out or os.path.join(
            CAPTURES_DIR, f"{args.transport}_{args.bytes // 1000}kb.bin")
        one_capture(args.rate, out)


if __name__ == "__main__":
    main()
