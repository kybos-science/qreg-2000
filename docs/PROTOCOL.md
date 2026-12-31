<!--
SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
SPDX-License-Identifier: CC-BY-4.0
-->

# Kybos QREG — using it as a randomness source

This is a hardware random number generator. It hands you bytes over USB or
Bluetooth. This document is everything needed to write a client.

It is written to be read by an AI assistant as well as a person: the protocol
is stated exactly, so code can be written from this file alone without
guessing.

---

## 1. What it is, and what it is not

**What it is.** Two independent sources of quantum avalanche noise. Each is sampled, the
two channels are XORed together, the result goes through von Neumann debiasing.
Rev A boards then XOR it with a PRNG stream; rev B boards do not. The output is unpredictable bytes at up
to ~3 kB/s (25 kbit/s). Physical noise, not a software algorithm — so the output does not
repeat when a seed repeats, and there is no internal state an attacker can
recover.

**What it is good for.** Monte Carlo simulation. Bootstrap resampling.
Randomised backtests and shuffling of historical windows. Choosing sample
orders so a result is not an artefact of sequence. Seeding a fast software PRNG
when you need volume. Anything where you want randomness that is not
reproducible from a seed and not correlated with anything else in your system.

**What it is not.** It has no information about markets, prices, or the future.
The bytes are unpredictable, which is precisely the property that makes them
useless for prediction: an unpredictable source cannot tell you which way a
stock will move. If a strategy appears to profit from *which* random numbers
arrived, that is overfitting — the same strategy will fail on the next stream,
and the device is a good way to prove that to yourself, since you can draw a
fresh independent stream on demand.

Statistical validation lives in `docs/VALIDATION.md` (NIST SP 800-22 battery).
The device is **not** certified to any cryptographic standard, so do not use it
as the sole entropy source for key generation in anything that matters. For
simulation and sampling it is excellent.

---

## 2. Physical setup

Plug it into USB. That is the whole setup — USB powers it and carries data.

The face has five white pips arranged as a die. The **north-west pip** reports
power state, the **south-east pip** reports link state, and the red
(south-west) and green (north-east) pips show the on-device roll result. If the north-west pip blinks fast, that
is a power fault; everything else is normal operation.

There is no battery fitted and none is needed for USB use.

---

## 3. USB (recommended)

The device appears as a USB CDC serial port.

- **macOS:** `/dev/cu.usbmodem*`
- **Linux:** `/dev/ttyACM*`
- **Windows:** a `COM` port

**Baud rate is 115200**, 8N1. (USB CDC ignores the actual baud value, but
libraries want one.)

### Command set

Send a single ASCII character. No newline required, no echo.

| char | effect |
|---|---|
| `r` | **run** — resume streaming conditioned random bytes (the device streams from boot) |
| `s` | **stop** — stop streaming and print one status JSON line |
| `w` | start BLE advertising (see §4) |
| `2` `4` `6` `8` `0` | sample rate 20 / 40 / 60 / 80 / 100 kHz |

While streaming, everything arriving on the port is entropy — raw bytes, no
framing, no delimiters. Just read and use them.

`s` replies with `\n`, then one line of JSON, then `\n`. Send `s` before
parsing status, and `r` to resume.

Diagnostics (`X`, `Y`, `p`, `P`, `A`, `B`, and on the product board `v`, `V`)
exist for bring-up and validation. **Leave them alone** — `p` disables
rev A's whitening XOR (rev B has none) and `v` switches off the analogue high-voltage rail, i.e. turns
the entropy source off while the stream keeps flowing.

### Minimal Python client

```python
import serial, glob

port = glob.glob('/dev/cu.usbmodem*') or glob.glob('/dev/ttyACM*')
ser = serial.Serial(port[0], 115200, timeout=5)

ser.write(b'r')                  # resume, in case an earlier client paused it
data = ser.read(4096)            # 4096 random bytes, ~1.3 s at the default rate
ser.write(b's')                  # stop
```

### Turning bytes into what you actually want

Use the bytes as an entropy source, not as numbers directly. Python's
`random.Random` accepts a seed, and for unbiased integers use rejection
sampling rather than modulo (modulo skews the distribution):

```python
def randbelow(n, stream):
    """Uniform integer in [0, n) from a byte stream. No modulo bias."""
    k = (n - 1).bit_length()
    nbytes = (k + 7) // 8
    while True:
        v = int.from_bytes(stream(nbytes), 'big') >> (nbytes * 8 - k)
        if v < n:
            return v
```

For bulk simulation, draw a seed from the device and run a fast PRNG:

```python
import numpy as np
seed = int.from_bytes(read_from_device(32), 'big')
rng = np.random.default_rng(seed)      # millions of draws/sec, true-random seed
```

That gives you speed with a seed nobody can guess or reproduce — which is
usually what you want for backtests you intend to trust.

---

## 4. Bluetooth LE

Send `w` over USB once to start advertising. It advertises as **`Kybos QREG`**.

BLE is slower than USB (a few kB/s) and is there for untethered use. If the
device is on a cable, use USB.

### GATT layout

All UUIDs follow the pattern `51b1000X-8e4e-4b8a-9e0b-2a1d3c6f9d42`:

| | UUID | use |
|---|---|---|
| Service | `51b10001-8e4e-4b8a-9e0b-2a1d3c6f9d42` | |
| **DATA** | `51b10002-…` | notify — random bytes |
| **CTRL** | `51b10003-…` | write — same one-byte commands as USB |
| **STAT** | `51b10004-…` | read — the status JSON |

### Frame format

DATA notifications are **not** raw bytes. Each carries a 2-byte little-endian
sequence number first:

```
[seq_lo, seq_hi, payload...]
```

Sequence wraps at 65536. Track it and you can detect dropped frames — BLE
notifications are not guaranteed delivery, so **check for gaps and discard
incomplete runs** if you need an exact count of unbiased bytes.

```python
seq = data[0] | (data[1] << 8)
payload = data[2:]
```

### Minimal Python client (bleak)

```python
import asyncio
from bleak import BleakScanner, BleakClient

DATA = "51b10002-8e4e-4b8a-9e0b-2a1d3c6f9d42"
CTRL = "51b10003-8e4e-4b8a-9e0b-2a1d3c6f9d42"

async def main():
    dev = await BleakScanner.find_device_by_name("Kybos QREG")
    async with BleakClient(dev) as c:
        buf = bytearray()
        expected = None
        def on_data(_, data):
            nonlocal expected
            seq = data[0] | (data[1] << 8)
            if expected is not None and seq != expected:
                print("dropped frames")          # gap — handle it
            expected = (seq + 1) & 0xFFFF
            buf.extend(data[2:])
        await c.start_notify(DATA, on_data)
        await c.write_gatt_char(CTRL, b"r")      # start
        await asyncio.sleep(5)
        await c.write_gatt_char(CTRL, b"s")      # stop
        print(len(buf), "bytes")

asyncio.run(main())
```

---

## 5. Status JSON — check this before trusting a batch

Send `s` (USB) or read STAT (BLE). Fields that matter to a consumer:

| field | meaning |
|---|---|
| **`healthy`** | **the one to check.** `false` = the entropy source is not producing. Discard the batch. |
| `blocks` | health-test blocks completed since boot |
| `failed` | health-test failures since boot. Should be `0` |
| `stalled` | source has stopped producing |
| `dropped_bytes` | ring buffer overran — you read too slowly. Bytes were lost, not corrupted |
| `raw_duty_a`, `raw_duty_b` | per-channel raw duty cycle. Expect ≈0.5; far from it means a sick channel |
| `z` | bias z-score of the conditioned output |
| `vn_yield` | von Neumann yield. Expect ≈0.5 |
| `sample_hz` | current sample rate |
| `prng` | `true` = whitening XOR on. **Should be `true` on rev A; always `false` on rev B** |
| `hv` | `true` = analogue rail on. **Should be `true`** |

**The health check is time-driven, not stream-driven**, deliberately: a total
source failure stops the stream, so any check driven by the stream would never
fire. A dead source is caught within about 8 seconds at 100 kHz.

Practical rule: read `healthy` at the start and end of any batch you intend to
rely on, and throw the batch away if either says `false` or if `dropped_bytes`
increased and your application needs an exact count.

---

## 6. Throughput

| rate | approximate output |
|---|---|
| 20 kHz | ~0.6 kB/s (5 kbit/s) |
| 100 kHz | ~3.1 kB/s (25 kbit/s) |

Output is roughly a quarter of the sample rate in bits, because von Neumann
debiasing discards about half the input and pairs are consumed two at a time.
BLE is slower still. If you need megabytes, seed a software PRNG from the
device rather than streaming everything.

---

## 7. Troubleshooting

| symptom | cause |
|---|---|
| no serial port appears | charge-only USB cable — swap it |
| port appears, no data | send `r`; an earlier `s` pauses the stream until `r` or a reboot |
| `healthy: false` | check `hv` is `true`; the `v` command turns the analogue rail off |
| output looks non-random | on rev A, check `prng` is `true`; the `p` command disables whitening |
| BLE not found | send `w` over USB first; advertising is off at boot |
| `dropped_bytes` climbing | read faster, or lower the sample rate |

---

## 8. Licence and provenance

Open hardware. Design files, firmware and validation results are in the repo.
The generator, the conditioning pipeline and the NIST results are all
inspectable — `docs/VALIDATION.md` is the one to read if you want to know how
far the randomness claims have actually been tested, and where they stop.
