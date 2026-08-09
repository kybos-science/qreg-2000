# SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
# SPDX-License-Identifier: Apache-2.0
"""Live terminal monitor for the Kybos QREG entropy stream.

Watch the stream while you poke at the hardware — adjust the boost converter,
sag the supply rail, touch a wire — and see the statistics move in real time.
Everything shown is computed host-side from the arriving bytes; the device is
never interrupted mid-stream (no status requests, which would corrupt it).

The centrepiece is the braille bit field: recent bits drawn as a real bitmap,
two dots wide and four tall per character. Conditioned output looks like TV
static. Any periodic structure — a stuck bit, a mains-frequency modulation, a
repeating pattern — shows up as stripes or texture you can see instantly.

Examples:

  # live USB monitor at the current sample rate:
  uv run host/monitor.py

  # live USB monitor at 100 kHz sampling, teeing the session to a file:
  uv run host/monitor.py --rate 100000 --record captures/bench_session.bin

  # replay a capture you already have, at a realistic pace (no device needed):
  uv run host/monitor.py --file captures/usb.bin --replay-rate 12000

Ctrl-C stops the monitor and prints a final summary (totals, overall monobit z).

Reading the display:
  z (window)  monobit z over the last --window bytes; |z| > 2 is worth a look,
              |z| > 3 is a loud flag. Expect it to wander around zero.
  z (total)   same statistic over the whole session — this one should stay
              small; it converges as bytes accumulate.
  sparkline   one z sample per second, so the last minute of drift is visible
              at a glance. That is what makes "sag the rail and watch" work.
  histogram   32 buckets across 0-255, mid-height = expected. Lumpy is bad.
"""

import argparse
import glob
import os
import shutil
import sys
import time

import numpy as np
import serial as pyserial

from capture import CAPTURES_DIR, RATE_CMDS, SETTLE_S, find_port

# Braille cells pack 2x4 dots; these are the bit weights per (row, col) dot.
BRAILLE_BASE = 0x2800
BRAILLE_DOTS = np.array([[0x01, 0x08],
                         [0x02, 0x10],
                         [0x04, 0x20],
                         [0x40, 0x80]], dtype=np.uint16)

SPARK = " ▁▂▃▄▅▆▇█"
BARS = "▁▂▃▄▅▆▇█"

TEX_W, TEX_H = 60, 12  # characters -> 120x48 bits
HIST_BUCKETS = 32
SPARK_LEN = 60  # one sample per second -> last minute


# ---------------------------------------------------------------- sources

class FileSource:
    """Replay a saved capture at a chosen pace, so it looks like a device."""

    def __init__(self, path: str, rate_bps: int):
        if not os.path.exists(path):
            sys.exit(f"no such file: {path}")
        self.f = open(path, "rb")
        self.size = os.path.getsize(path)
        if self.size == 0:
            sys.exit(f"{path} is empty — nothing to replay")
        self.rate = rate_bps
        self.label = f"replay {os.path.basename(path)} @ {rate_bps} B/s"
        self.last = time.monotonic()

    def read(self) -> bytes:
        time.sleep(0.02)
        now = time.monotonic()
        want = int(self.rate * (now - self.last))
        if want <= 0:
            return b""
        self.last = now
        chunk = self.f.read(want)
        if not chunk:  # loop the file rather than ending the session
            self.f.seek(0)
            chunk = self.f.read(want)
        return chunk

    def close(self) -> None:
        self.f.close()


class UsbSource:
    """Serial stream, set up exactly like capture.py's capture_usb()."""

    def __init__(self, port: str, rate: int | None):
        self.ser = pyserial.Serial(find_port(port), 115200, timeout=0.05)
        if rate:
            self.ser.write(RATE_CMDS[rate])
        self.ser.write(b"r")
        time.sleep(SETTLE_S)  # discard the settle window, as capture.py does
        self.ser.reset_input_buffer()
        self.label = f"usb {self.ser.port}" + (f" @ {rate} Hz" if rate else "")

    def read(self) -> bytes:
        try:
            return self.ser.read(max(1, min(8192, self.ser.in_waiting)))
        except (OSError, pyserial.SerialException) as e:
            raise DeviceGone(str(e)) from e

    def close(self) -> None:
        try:
            self.ser.close()
        except Exception:
            pass


class DeviceGone(Exception):
    """The device vanished mid-stream (unplugged, reset, cable knocked)."""


# ------------------------------------------------------------ statistics

class Stats:
    """Running totals plus a sliding window of the most recent bytes."""

    def __init__(self, window_bytes: int):
        self.window = bytearray()
        self.window_bytes = window_bytes
        self.total_bytes = 0
        self.total_ones = 0
        self.t0 = time.monotonic()
        self.recent = []  # (timestamp, nbytes) for the throughput estimate
        self.z_history = []
        self.last_spark = self.t0
        # popcount lookup: cheaper than unpacking every byte we ever see
        self.popcount = np.unpackbits(
            np.arange(256, dtype=np.uint8)[:, None], axis=1).sum(axis=1)

    def feed(self, chunk: bytes) -> None:
        arr = np.frombuffer(chunk, dtype=np.uint8)
        self.total_bytes += arr.size
        self.total_ones += int(self.popcount[arr].sum())
        self.window.extend(chunk)
        if len(self.window) > self.window_bytes:
            del self.window[:len(self.window) - self.window_bytes]
        now = time.monotonic()
        self.recent.append((now, arr.size))
        self.recent = [(t, n) for t, n in self.recent if now - t < 3.0]

    @property
    def elapsed(self) -> float:
        return time.monotonic() - self.t0

    def throughput(self) -> float:
        if len(self.recent) < 2:
            return 0.0
        span = self.recent[-1][0] - self.recent[0][0]
        return sum(n for _, n in self.recent[1:]) / span if span > 0 else 0.0

    def total_z(self) -> float:
        return monobit_z(self.total_ones, self.total_bytes * 8)

    def sample_spark(self, z: float) -> None:
        """One z sample per second, so the sparkline spans a real minute."""
        if time.monotonic() - self.last_spark >= 1.0:
            self.last_spark = time.monotonic()
            self.z_history.append(z)
            del self.z_history[:-SPARK_LEN]


def monobit_z(ones: int, nbits: int) -> float:
    """Standard normal deviate of the ones count. Zero mean, unit variance."""
    if nbits == 0:
        return 0.0
    return (2 * ones - nbits) / np.sqrt(nbits)


def runs_z(bits: np.ndarray) -> float:
    """NIST runs-test statistic: too few runs means clumping, too many means
    alternation. Cheap — one diff over the window."""
    n = bits.size
    if n < 100:
        return 0.0
    pi = bits.mean()
    if abs(pi - 0.5) > 2 / np.sqrt(n):  # runs test is undefined off-balance
        return float("nan")
    runs = int(np.count_nonzero(bits[1:] != bits[:-1])) + 1
    return (runs - 2 * n * pi * (1 - pi)) / (2 * np.sqrt(2 * n) * pi * (1 - pi))


def chisq_z(counts: np.ndarray) -> float:
    """Byte-value uniformity as a single number: chi-square over 256 bins,
    normalised to a z-score (255 df, so mean 255, variance 510)."""
    n = counts.sum()
    if n < 2560:
        return 0.0
    exp = n / 256.0
    chi2 = float(((counts - exp) ** 2 / exp).sum())
    return (chi2 - 255) / np.sqrt(510)


# --------------------------------------------------------------- drawing

def braille_field(bits: np.ndarray, w: int, h: int) -> list[str]:
    """Render bits as a w x h field of braille characters (2x4 dots each)."""
    need = w * 2 * h * 4
    if bits.size < need:
        bits = np.concatenate([np.zeros(need - bits.size, dtype=np.uint8), bits])
    grid = bits[-need:].reshape(h, 4, w, 2).astype(np.uint16)
    codes = (grid * BRAILLE_DOTS[None, :, None, :]).sum(axis=(1, 3)) + BRAILLE_BASE
    return ["".join(chr(c) for c in row) for row in codes]


def gauge(z: float, width: int = 41) -> str:
    """Text needle over a -4..+4 scale with the |z|=2 and |z|=3 bands marked."""
    half = width // 2
    track = [" "] * width
    for mark, ch in ((2, ":"), (3, "|")):
        for sign in (-1, 1):
            i = half + int(round(sign * mark * half / 4))
            if 0 <= i < width:
                track[i] = ch
    track[half] = "+"
    pos = half + int(round(max(-4.0, min(4.0, z)) * half / 4))
    track[max(0, min(width - 1, pos))] = "#"
    return "-4 [" + "".join(track) + "] +4"


def flag(z: float) -> str:
    a = abs(z)
    if a != a:  # NaN
        return "n/a "
    return "FLAG" if a > 3 else ("warn" if a > 2 else "ok  ")


def fmt_z(z: float) -> str:
    """Fixed-width z, so a wildly broken stream cannot wreck the layout."""
    if z != z:  # NaN — the statistic does not apply to this window
        return "    n/a"
    if abs(z) >= 1000:
        return "  >+999" if z > 0 else "  <-999"
    return f"{z:+7.3f}"


def sparkline(values: list[float]) -> str:
    """z-scores mapped onto -4..+4; the middle glyph is z ~ 0."""
    out = []
    for v in values:
        lvl = int(round((max(-4.0, min(4.0, v)) + 4) / 8 * (len(SPARK) - 2))) + 1
        out.append(SPARK[lvl])
    return "".join(out)


def histogram(counts: np.ndarray, buckets: int) -> str:
    """Byte-value counts folded into `buckets` bars. Flat = mid height."""
    fold = counts.reshape(buckets, 256 // buckets).sum(axis=1)
    exp = fold.mean()
    if exp <= 0:
        return " " * buckets
    # 4/8 height is dead flat, so a lumpy histogram reads as a ragged skyline.
    lvl = np.clip(np.round(fold / exp * 4).astype(int) - 1, 0, 7)
    return "".join(BARS[i] for i in lvl)


def render(st: Stats, label: str, cols: int, rows: int) -> list[str]:
    win = np.frombuffer(bytes(st.window), dtype=np.uint8)
    bits = np.unpackbits(win) if win.size else np.zeros(0, dtype=np.uint8)
    zw = monobit_z(int(bits.sum()), bits.size)
    st.sample_spark(zw)
    counts = np.bincount(win, minlength=256) if win.size else np.zeros(256, int)

    hdr = (f"Kybos QREG monitor — {label}"
           f"   {st.total_bytes:,} B   {st.throughput():8.0f} B/s"
           f"   {st.elapsed:6.1f} s")
    lines = [hdr[:cols]]

    # Degrade to numbers only when the terminal cannot hold the bit field.
    tex_w = min(TEX_W, (cols - 2) // 1)
    tex_h = min(TEX_H, rows - 11)
    if tex_w >= 20 and tex_h >= 3:
        lines.append(f"bits (newest {tex_w * 2 * tex_h * 4} bits, MSB first)")
        lines += braille_field(bits, tex_w, tex_h)
    else:
        lines.append("(terminal too small for the bit field — resize to "
                     f"{TEX_W + 2}x{TEX_H + 11})")
    lines.append("")

    zt, rz, cz = st.total_z(), runs_z(bits), chisq_z(counts)
    # The gauge and sparkline shrink with the window; both stay centred/scaled.
    gw = max(9, min(41, cols - 20) | 1)  # odd width keeps z=0 in the middle
    spark_w = max(10, min(SPARK_LEN, cols - 28))
    lines.append(f"monobit z  window({len(st.window):>7} B) {fmt_z(zw)} {flag(zw)}"
                 f"   total {fmt_z(zt)} {flag(zt)}")
    lines.append("           " + gauge(zw, gw))
    lines.append(f"z / 1 s    [{sparkline(st.z_history[-spark_w:]):<{spark_w}}]"
                 f"  last {len(st.z_history)} s")
    lines.append(f"runs z     {fmt_z(rz)} {flag(rz)}"
                 f"      byte-uniformity z {fmt_z(cz)} {flag(cz)}")
    lines.append(f"bytes      [{histogram(counts, HIST_BUCKETS)}]  0-255 in "
                 f"{HIST_BUCKETS} buckets (flat = good)")
    lines.append("")
    lines.append("Ctrl-C to stop.")
    return [ln[:cols] for ln in lines]


def draw(lines: list[str]) -> None:
    """Redraw in place: home the cursor, clear each line as we overwrite it."""
    out = ["\x1b[H"]
    for ln in lines:
        out.append(ln + "\x1b[K\n")
    out.append("\x1b[J")  # drop anything left below from a taller frame
    sys.stdout.write("".join(out))
    sys.stdout.flush()


# ------------------------------------------------------------------ main

def summary(st: Stats, reason: str) -> None:
    z = st.total_z()
    print(f"\n{reason}")
    print(f"  bytes    {st.total_bytes:,} in {st.elapsed:.1f} s "
          f"({st.total_bytes / max(st.elapsed, 1e-9):.0f} B/s avg)")
    print(f"  ones     {st.total_ones:,} of {st.total_bytes * 8:,} bits "
          f"({st.total_ones / max(st.total_bytes * 8, 1):.6f})")
    print(f"  monobit  z = {z:+.3f}  ({flag(z).strip()})")


def monitor(src, st: Stats, fps: float, record: str | None) -> None:
    rec = open(record, "wb") if record else None
    interval = 1.0 / fps
    next_draw = 0.0
    idle_since = time.monotonic()
    try:
        sys.stdout.write("\x1b[?25l\x1b[2J")  # hide cursor, clear once
        while True:
            chunk = src.read()
            if chunk:
                st.feed(chunk)
                if rec:
                    rec.write(chunk)
                idle_since = time.monotonic()
            elif time.monotonic() - idle_since > 10:
                raise DeviceGone("no bytes for 10 s")
            now = time.monotonic()
            if now >= next_draw:
                next_draw = now + interval
                cols, rows = shutil.get_terminal_size((80, 24))
                draw(render(st, src.label, cols, rows))
    finally:
        sys.stdout.write("\x1b[?25h")  # always give the cursor back
        sys.stdout.flush()
        if rec:
            rec.close()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-t", "--transport", choices=["usb", "ble"], default="usb")
    p.add_argument("--rate", type=int, choices=sorted(RATE_CMDS), default=None,
                   help="set device sample rate before streaming")
    p.add_argument("--port", default="auto", help="serial port (usb transport)")
    p.add_argument("--file", default=None,
                   help="replay this capture instead of reading a device")
    p.add_argument("--replay-rate", type=int, default=12000,
                   help="replay pace in bytes/sec (--file only)")
    p.add_argument("--record", default=None,
                   help="tee the live stream to this file while monitoring; a "
                        "bare filename lands in <repo>/captures/")
    p.add_argument("--window", type=int, default=32768,
                   help="sliding-window size in bytes for the windowed stats")
    p.add_argument("--fps", type=float, default=8.0, help="redraws per second")
    args = p.parse_args()

    if args.file:
        src = FileSource(args.file, args.replay_rate)
    elif args.transport == "ble":
        sys.exit("BLE monitoring is not implemented yet — use -t usb, or "
                 "capture over BLE with host/capture.py -t ble and replay it "
                 "here with --file.")
    else:
        try:
            src = UsbSource(args.port, args.rate)
        except (OSError, pyserial.SerialException) as e:
            sys.exit(f"could not open the serial port: {e}")

    record = args.record
    if record:
        # Bare filenames go to <repo>/captures/, as capture.py's outputs do.
        if not os.path.dirname(record):
            record = os.path.join(CAPTURES_DIR, record)
        os.makedirs(os.path.dirname(os.path.abspath(record)), exist_ok=True)

    st = Stats(args.window)
    try:
        monitor(src, st, args.fps, record)
    except KeyboardInterrupt:
        summary(st, "stopped (Ctrl-C).")
    except DeviceGone as e:
        summary(st, f"device stopped streaming ({e}) — check the cable, the "
                    "power rail, and whether the board reset.")
    finally:
        src.close()
    if record:
        print(f"  recorded -> {record}")


if __name__ == "__main__":
    main()
