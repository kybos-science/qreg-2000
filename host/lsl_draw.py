# SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
# SPDX-License-Identifier: Apache-2.0
"""Publish host-side draw boundaries over LSL. See docs/LSL.md."""

import argparse
import json
import math
from pathlib import Path
import re
import time

from capture import capture_usb

DRAW_BYTES = 8192


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lsl", action="store_true", required=True,
                        help="advertise draw markers on the local network")
    parser.add_argument("--lsl-session", required=True,
                        help="public run label, e.g. run-03 (no personal identifiers)")
    parser.add_argument("--wait", type=float, default=30,
                        help="maximum seconds to wait for a subscriber (default 30)")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--synthetic", action="store_true",
                      help="send a simulated marker pair without reading or writing bytes")
    mode.add_argument("--out", type=Path, help="local file for one real 8192-byte USB draw")
    parser.add_argument("--port", help="USB serial port (default auto)")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", args.lsl_session):
        parser.error("--lsl-session must contain 1-64 letters, digits, underscores or hyphens")
    if not math.isfinite(args.wait) or args.wait <= 0:
        parser.error("--wait must be finite and positive")
    if args.synthetic and args.port is not None:
        parser.error("--port requires --out")
    if args.out is not None and (args.out.exists() or args.out.is_symlink()):
        parser.error("choose a new output file for this draw")
    return args


def encode_marker(session, synthetic, seq, event):
    """Serialize only the public fields shared with other Kybos outlets."""
    return json.dumps({
        "schema": "kybos.events.v1",
        "session": session,
        "source": "qreg",
        "event": event,
        "seq": seq,
        "synthetic": synthetic,
        "bytes": DRAW_BYTES,
    }, separators=(",", ":"))


def run(args, lsl):
    info = lsl.StreamInfo("Kybos.QREG", "Markers", 1, lsl.IRREGULAR_RATE,
                          lsl.cf_string, f"kybos.qreg.{args.lsl_session}")
    outlet = lsl.StreamOutlet(info)
    print("Waiting for a Kybos.QREG subscriber", flush=True)
    if not outlet.wait_for_consumers(args.wait):
        raise SystemExit("No LSL subscriber connected. No draw attempted.")

    if not args.synthetic:
        try:
            answer = input("Check the recorder, then type DRAW to start one USB draw: ")
        except EOFError:
            answer = ""
        if answer.strip() != "DRAW":
            raise SystemExit("Draw cancelled. No USB device opened.")
        if not outlet.have_consumers():
            raise SystemExit("Subscriber disconnected. No draw attempted.")

    def mark(seq, event):
        timestamp = lsl.local_clock()
        payload = encode_marker(args.lsl_session, args.synthetic, seq, event)
        outlet.push_sample([payload], timestamp=timestamp)

    mark(1, "draw_requested")
    try:
        try:
            if args.synthetic:
                time.sleep(0.25)
            else:
                capture_usb(args.port or "auto", DRAW_BYTES, None, str(args.out),
                            read_timeout=30, exclusive=True)
        except (Exception, KeyboardInterrupt, SystemExit):
            mark(2, "draw_failed")
            raise
        mark(2, "draw_completed")
    finally:
        # Keep the one-shot outlet alive briefly for asynchronous transmission.
        time.sleep(0.5)


def main():
    args = parse_args()
    try:
        import pylsl
    except (ImportError, RuntimeError) as error:
        raise SystemExit("Run with 'uv run --with pylsl' and a working liblsl runtime.") from error
    run(args, pylsl)


if __name__ == "__main__":
    main()
