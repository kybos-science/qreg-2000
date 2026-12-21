#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
# SPDX-License-Identifier: Apache-2.0
"""One command that tells you whether a Kybos QREG is real.

This is the tool for the sceptic — the person who has just unboxed an open
hardware random number generator and wants to know, without taking anyone's
word for it and without a logic analyser, that the bits are coming from a
physical avalanche process and not from a PRNG with good PR.

Passing a statistical battery proves almost nothing on its own: a seeded
xorshift passes most of SP 800-22 and contains 32 bits of entropy in total. So
this tool does not just measure the output. It reaches into the instrument,
takes the physical noise source away, and checks that the randomness goes away
with it.

    uv run host/selftest.py                 # full run, ~2 minutes
    uv run host/selftest.py --quick         # skip the long captures

Stages:

  1  identity        firmware profile, sample rate, transport ownership
  2  startup health  the device's own power-on health verdict
  3  raw channels    1,000,000 raw samples PER CHANNEL, straight off the
                     comparators, unconditioned. Per-channel min-entropy by the
                     SP 800-90B Most Common Value and Markov estimators, duty,
                     autocorrelation, and the A-B cross-correlation the whole
                     XOR defence rests on.
  4  HV rail off     product boards only, and the test that matters most. Cut
                     the rail that biases the avalanche diodes and the source is gone.
                     Both channels must collapse to a rail and the entropy must
                     go with them. If the numbers barely move, the bits were
                     never coming from the avalanche.
  5  whitening off   bypass the xorshift XOR and re-measure. The conditioned
                     stream must stand up bare. If it only looks good with the
                     PRNG engaged, the PRNG is doing the work.
  6  conditioned     the normal output, with the pipeline's own arithmetic
                     checked against the measured duties.
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np
import serial as pyserial

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from capture import find_port, read_status_line  # noqa: E402

RAW_PAIRS = 1_000_000          # what the 'X' command emits, per channel
RAW_BYTES = RAW_PAIRS // 4     # four sample-pairs per byte
GREEN, RED, YELLOW, DIM, OFF = "\033[32m", "\033[31m", "\033[33m", "\033[2m", "\033[0m"

results = []


def check(name, ok, detail, soft=False):
    ok = bool(ok)   # numpy comparisons yield np.bool_, which json cannot encode
    mark = f"{GREEN}pass{OFF}" if ok else (f"{YELLOW}warn{OFF}" if soft else f"{RED}FAIL{OFF}")
    print(f"  [{mark}] {name}: {detail}")
    results.append((name, ok or soft))
    return ok


# ---------------------------------------------------------------- entropy --

def mcv(bits):
    """SP 800-90B 6.3.1 Most Common Value min-entropy estimate."""
    L = len(bits)
    c = max(int(bits.sum()), L - int(bits.sum()))
    p = c / L
    p_u = min(1.0, p + 2.576 * math.sqrt(p * (1 - p) / (L - 1)))
    return -math.log2(p_u)


def markov(bits):
    """SP 800-90B 6.3.3 Markov estimate — the one that sees correlation."""
    a, b = bits[:-1], bits[1:]
    n00 = int(((a == 0) & (b == 0)).sum()); n01 = int(((a == 0) & (b == 1)).sum())
    n10 = int(((a == 1) & (b == 0)).sum()); n11 = int(((a == 1) & (b == 1)).sum())
    c0, c1 = n00 + n01, n10 + n11
    P = ((n00 / c0 if c0 else 0, n01 / c0 if c0 else 0),
         (n10 / c1 if c1 else 0, n11 / c1 if c1 else 0))
    P0 = float((bits == 0).mean())
    best = 0.0
    for start, p0 in ((0, P0), (1, 1 - P0)):
        p, cur = p0, start
        for _ in range(127):
            step = max(P[cur])
            cur = 0 if P[cur][0] >= P[cur][1] else 1
            p *= step
        best = max(best, p)
    return min(1.0, -math.log2(best) / 128) if best > 0 else 1.0


def channel_stats(bits):
    duty = float(bits.mean())
    x = bits.astype(float) - duty
    r1 = float((x[:-1] * x[1:]).mean() / x.var()) if x.var() > 0 else 0.0
    return dict(duty=duty, h_mcv=mcv(bits), h_markov=markov(bits), lag1=r1,
                h=min(mcv(bits), markov(bits)))


# ------------------------------------------------------------------- i/o --

def drain(ser, nbytes, timeout=60):
    ser.reset_input_buffer()
    buf = bytearray()
    t0 = time.monotonic()
    while len(buf) < nbytes:
        chunk = ser.read(min(8192, nbytes - len(buf)))
        buf += chunk
        if not chunk and time.monotonic() - t0 > timeout:
            break
    return bytes(buf), time.monotonic() - t0


def discard(ser, seconds):
    """Wait while reading, so nothing stale is left queued for the next capture."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        ser.read(max(1, ser.in_waiting))


def raw_capture(ser, label):
    """Command a raw capture and unpack it into two channel bitstreams."""
    ser.write(b"X"); ser.flush()
    data, dt = drain(ser, RAW_BYTES, timeout=90)
    if len(data) < RAW_BYTES // 2:
        return None, None, dt
    d = np.frombuffer(data, dtype=np.uint8)
    # four sample-pairs per byte: A in the low nibble, B in the high nibble
    A = np.empty(len(d) * 4, dtype=np.uint8)
    B = np.empty(len(d) * 4, dtype=np.uint8)
    for i in range(4):
        A[i::4] = (d >> i) & 1
        B[i::4] = (d >> (4 + i)) & 1
    print(f"       {DIM}{label}: {len(data)} B in {dt:.1f}s "
          f"-> {len(A)} samples/channel{OFF}")
    return A, B, dt


def cross(A, B):
    a = A.astype(float) - A.mean(); b = B.astype(float) - B.mean()
    if a.var() == 0 or b.var() == 0:
        return 0.0, 0.0
    r = float((a * b).mean() / math.sqrt(a.var() * b.var()))
    mi = 0.0
    for i in (0, 1):
        for j in (0, 1):
            p = float(((A == i) & (B == j)).mean())
            if p > 0:
                mi += p * math.log2(p / (float((A == i).mean()) * float((B == j).mean())))
    return r, mi


# ----------------------------------------------------------------- main --

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="auto")
    ap.add_argument("--quick", action="store_true", help="skip the long captures")
    ap.add_argument("--json", default=None, help="write the full report here")
    args = ap.parse_args()

    report = {}
    ser = pyserial.Serial(find_port(args.port), 115200, timeout=2)
    time.sleep(0.3)

    # -- 1. identity ------------------------------------------------------
    print(f"\n{DIM}1. identity{OFF}")
    st = read_status_line(ser)
    report["status_initial"] = st
    has_hv = "rolls" in st
    revB = st.get("board") == "revb"
    # rev B's rail holds 9.4 uF behind the 1.24M bias resistors, so it takes
    # tens of seconds to fall below the zeners; rev A's boost simply stops.
    hv_off_s, hv_on_s = (35.0, 10.0) if revB else (1.5, 2.0)
    deadline = time.monotonic() + 15
    while revB and not (st["ready"] and st["blocks"]) and time.monotonic() < deadline:
        time.sleep(1)
        st = read_status_line(ser)
    check("device responds", True, f"sample_hz={st['sample_hz']}, "
          f"profile={'rev B' if revB else 'rev A' if has_hv else 'bench'}, stream={st.get('stream','?')}")
    check("diagnostics idle", st.get("raw", False) is False and st.get("prng", True) is (not revB)
          and st.get("hv", True) is True,
          f"raw={st.get('raw')}, prng={st.get('prng')}, hv={st.get('hv')}")

    # -- 2. the device's own health verdict --------------------------------
    print(f"\n{DIM}2. device health{OFF}")
    check("self-reported healthy", st["healthy"], f"healthy={st['healthy']}")
    check("no dropped bytes", st["dropped_bytes"] == 0, f"dropped={st['dropped_bytes']}")
    fail_rate = st["failed"] / max(1, st["blocks"])
    check("health-block failure rate at chance", fail_rate < 0.05,
          f"{st['failed']}/{st['blocks']} = {fail_rate*100:.2f}% "
          f"(1.24% expected at +/-2.5 sigma)", soft=True)

    if args.quick:
        print(f"\n{YELLOW}--quick: skipping raw, HV and whitening stages{OFF}")
    else:
        # -- 3. raw channels, unconditioned --------------------------------
        print(f"\n{DIM}3. raw channels (unconditioned, straight off the comparators){OFF}")
        A, B, _ = raw_capture(ser, "nominal")
        if A is None:
            check("raw capture", False, "device did not deliver a raw block")
        else:
            sa, sb = channel_stats(A), channel_stats(B)
            report["raw_nominal"] = dict(A=sa, B=sb)
            for nm, s_ in (("A", sa), ("B", sb)):
                check(f"channel {nm} alive", 0.05 < s_["duty"] < 0.95,
                      f"duty={s_['duty']:.4f}  H={s_['h']:.4f} bits/sample "
                      f"(mcv {s_['h_mcv']:.4f}, markov {s_['h_markov']:.4f})")
                check(f"channel {nm} uncorrelated in time", abs(s_["lag1"]) < 0.02,
                      f"lag-1 r = {s_['lag1']:+.5f}")
            r, mi = cross(A, B)
            report["raw_nominal"]["cross_r"] = r
            report["raw_nominal"]["cross_mi"] = mi
            check("channels independent of each other", abs(r) < 0.15,
                  f"A-B r = {r:+.5f}, mutual information = {mi:.2e} bits/sample "
                  f"(the XOR defence assumes this is small)")
            # A cutoff is only meaningful for a live channel. A dead one has
            # H = 0 and the formula divides by zero -- which is exactly what
            # happened the first time the 18 V rail was pulled on the bench.
            def rct(h):
                return 1 + math.ceil(20.0 / h) if h > 0.01 else None
            rct_a, rct_b = rct(sa["h"]), rct(sb["h"])
            fmt = lambda c: str(c) if c else "n/a (channel dead)"
            print(f"       {DIM}implied SP 800-90B RCT cutoffs: "
                  f"A={fmt(rct_a)}, B={fmt(rct_b)} (alpha=2^-20){OFF}")
            report["rct_cutoffs"] = dict(A=rct_a, B=rct_b)

            # -- 4. take the physical source away --------------------------
            if has_hv and st.get("hv") is not None:
                print(f"\n{DIM}4. HV rail off — removing the avalanche source{OFF}")
                ser.write(b"v"); ser.flush(); discard(ser, hv_off_s)
                A0, B0, _ = raw_capture(ser, "HV off")
                ser.write(b"V"); ser.flush(); discard(ser, hv_on_s)
                if A0 is None:
                    check("HV-off capture", False, "no data")
                else:
                    d0a, d0b = channel_stats(A0), channel_stats(B0)
                    report["raw_hv_off"] = dict(A=d0a, B=d0b)
                    # A RELATIVE collapse, not an absolute floor. With the bias
                    # removed the comparators do not necessarily rail hard --
                    # residual leakage leaves a strongly skewed but not quite
                    # stuck channel, and how far it gets differs per channel.
                    # What proves the source is physical is that the entropy
                    # falls by most of its value when the avalanche is removed.
                    fa = d0a["h"] / sa["h"] if sa["h"] > 0 else 1.0
                    fb = d0b["h"] / sb["h"] if sb["h"] > 0 else 1.0
                    dead = fa < 0.30 and fb < 0.30
                    report["raw_hv_off"]["retained_fraction"] = dict(A=fa, B=fb)
                    check("entropy dies with the HV rail", dead,
                          f"H_A {sa['h']:.4f} -> {d0a['h']:.4f} ({fa*100:.0f}% retained), "
                          f"H_B {sb['h']:.4f} -> {d0b['h']:.4f} ({fb*100:.0f}% retained). "
                          + ("Cutting the avalanche bias destroys the entropy — "
                             "the randomness is physical."
                             if dead else
                             "IT DID NOT DIE — the output is not coming from the avalanche."))
                st2 = read_status_line(ser)
                check("HV rail restored", st2.get("hv") is True, f"hv={st2.get('hv')}")
            else:
                print(f"\n{DIM}4. HV rail off — skipped (bench profile has no boost){OFF}")

            # -- 5. whitening off ------------------------------------------
            if revB:
                print(f"\n{DIM}5. whitening bypass — skipped (rev B has no PRNG; stage 6 is the bare stream){OFF}")
            else:
                print(f"\n{DIM}5. whitening bypassed — the stream must stand up bare{OFF}")
                ser.write(b"p"); ser.flush(); time.sleep(1.0)
                bare, dt = drain(ser, 200_000, timeout=120)
                ser.write(b"P"); ser.flush(); time.sleep(0.5)
                if len(bare) >= 100_000:
                    bits = np.unpackbits(np.frombuffer(bare, dtype=np.uint8))
                    ones = float(bits.mean())
                    z = (bits.sum() - len(bits) / 2) / math.sqrt(len(bits) / 4)
                    report["prng_off"] = dict(bytes=len(bare), ones=ones, z=z)
                    check("un-whitened output is unbiased", abs(z) < 5,
                          f"{len(bare)} B with the PRNG XOR off: ones={ones:.5f}, "
                          f"z={z:+.2f}. Von Neumann alone is carrying this.")
                else:
                    check("un-whitened capture", False, f"only {len(bare)} B")
                st3 = read_status_line(ser)
                check("whitening restored", st3.get("prng") is True, f"prng={st3.get('prng')}")

    # -- 6. conditioned output --------------------------------------------
    print(f"\n{DIM}6. conditioned output{OFF}")
    ser.write(b"r"); ser.flush(); time.sleep(0.5)
    cond, dt = drain(ser, 200_000, timeout=120)
    st4 = read_status_line(ser)
    report["status_final"] = st4
    if len(cond) >= 100_000:
        bits = np.unpackbits(np.frombuffer(cond, dtype=np.uint8))
        z = (bits.sum() - len(bits) / 2) / math.sqrt(len(bits) / 4)
        bps = len(cond) / dt
        check("conditioned stream unbiased", abs(z) < 5,
              f"{len(cond)} B, ones={bits.mean():.5f}, z={z:+.2f}")
        pa, pb = st4["raw_duty_a"], st4["raw_duty_b"]
        q = pa * (1 - pb) + pb * (1 - pa)
        pred = 2 * q * (1 - q)
        gap = st4["vn_yield"] - pred
        check("pipeline arithmetic self-consistent", abs(gap) < 0.02,
              f"vn_yield {st4['vn_yield']:.3f} vs 2q(1-q)={pred:.3f} predicted "
              f"from the raw duties, gap {gap:+.4f}")
        exp_bps = st4["sample_hz"] * st4["vn_yield"] / 16.0
        check("throughput matches the yield", abs(bps - exp_bps) / exp_bps < 0.15,
              f"{bps:.0f} B/s measured, {exp_bps:.0f} B/s predicted")
    ser.close()

    # -- verdict -----------------------------------------------------------
    passed = sum(1 for _, ok in results if ok)
    print(f"\n{'-'*66}")
    verdict = f"{GREEN}PASS{OFF}" if passed == len(results) else f"{RED}FAIL{OFF}"
    print(f"  {passed}/{len(results)} checks passed -> {verdict}")
    print(f"{'-'*66}")
    if args.json:
        report["checks"] = [{"name": n, "pass": ok} for n, ok in results]
        with open(args.json, "w") as f:
            json.dump(report, f, indent=2)
        print(f"  full report -> {args.json}")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
