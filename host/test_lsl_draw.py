# SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
# SPDX-License-Identifier: Apache-2.0
"""Offline marker contract tests. No USB, pylsl or network required."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import capture
import lsl_draw


class DrawTests(TestCase):
    def setUp(self):
        self.flags = ["--lsl", "--lsl-session", "run-1"]
        self.lsl = Mock(IRREGULAR_RATE=0.0, cf_string=3)
        self.lsl.local_clock.side_effect = [1.25, 4.5]
        self.outlet = self.lsl.StreamOutlet.return_value
        self.outlet.wait_for_consumers.return_value = True
        self.confirm = self.enterContext(patch("builtins.input", return_value="DRAW"))
        self.capture = self.enterContext(patch("lsl_draw.capture_usb"))
        self.enterContext(patch("lsl_draw.time.sleep"))
        self.enterContext(redirect_stdout(io.StringIO()))

    def check_pair(self, synthetic, terminal):
        calls = self.outlet.push_sample.call_args_list
        self.assertEqual(len(calls), 2)
        for i, (event, when) in enumerate([("draw_requested", 1.25), (terminal, 4.5)]):
            self.assertEqual(calls[i].kwargs, {"timestamp": when})
            [value] = calls[i].args[0]
            self.assertEqual(json.loads(value), {
                "schema": "kybos.events.v1", "source": "qreg",
                "session": "run-1", "seq": i + 1, "event": event,
                "synthetic": synthetic, "bytes": 8192,
            })

    def test_synthetic(self):
        args = lsl_draw.parse_args(self.flags + ["--synthetic"])
        lsl_draw.run(args, self.lsl)
        self.lsl.StreamInfo.assert_called_once_with(
            "Kybos.QREG", "Markers", 1, 0.0, 3, "kybos.qreg.run-1")
        self.capture.assert_not_called()
        self.confirm.assert_not_called()
        self.check_pair(True, "draw_completed")

    def test_usb_does_not_send_port_file_or_result(self):
        args = lsl_draw.parse_args(self.flags + ["--port", "private", "--out", "private.bin"])
        self.capture.return_value = b"secret"
        lsl_draw.run(args, self.lsl)
        self.capture.assert_called_once_with("private", 8192, None, "private.bin",
                                             read_timeout=30, exclusive=True)
        self.confirm.assert_called_once()
        self.check_pair(False, "draw_completed")

    def test_failure_does_not_send_exception(self):
        for error in (OSError("private"), SystemExit("private"), KeyboardInterrupt()):
            with self.subTest(error=type(error)):
                self.outlet.reset_mock()
                self.lsl.local_clock.side_effect = [1.25, 4.5]
                self.capture.side_effect = error
                args = lsl_draw.parse_args(self.flags + ["--out", "private.bin"])
                with self.assertRaises(type(error)):
                    lsl_draw.run(args, self.lsl)
                self.check_pair(False, "draw_failed")

    def test_timeout_prevents_capture(self):
        self.outlet.wait_for_consumers.return_value = False
        args = lsl_draw.parse_args(self.flags + ["--out", "private.bin", "--wait", "2"])
        with self.assertRaisesRegex(SystemExit, "No LSL subscriber"):
            lsl_draw.run(args, self.lsl)
        self.outlet.wait_for_consumers.assert_called_once_with(2.0)
        self.confirm.assert_not_called()
        self.capture.assert_not_called()
        self.outlet.push_sample.assert_not_called()

    def test_require_explicit_network_mode_and_draw_type(self):
        for flags in [
            self.flags[1:] + ["--synthetic"], ["--lsl", "--synthetic"], self.flags,
            self.flags + ["--synthetic", "--out", "private.bin"],
            self.flags + ["--synthetic", "--port", "private"],
            self.flags + ["--synthetic", "--wait", "nan"],
            self.flags + ["--synthetic", "--wait", "0"],
            ["--lsl", "--lsl-session", "a@b", "--synthetic"],
            self.flags + ["--out", __file__],
        ]:
            with self.subTest(flags=flags), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                lsl_draw.parse_args(flags)

    def test_existing_file_survives_race_during_usb_request(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "draw.bin"
            args = lsl_draw.parse_args(self.flags + ["--out", str(out), "--port", "mock"])
            out.write_bytes(b"existing")
            self.capture.side_effect = capture.capture_usb
            serial = self.enterContext(patch("capture.pyserial.Serial")).return_value
            serial.read.return_value = bytes(4096)
            self.enterContext(patch("capture.read_status_line", return_value={}))
            self.enterContext(patch("capture.tqdm"))
            with self.assertRaises(FileExistsError):
                lsl_draw.run(args, self.lsl)
            self.assertEqual(out.read_bytes(), b"existing")
            serial.close.assert_called_once()
            self.check_pair(False, "draw_failed")

    def test_stalled_usb_fails_and_closes_without_saving(self):
        self.capture.side_effect = capture.capture_usb
        serial = self.enterContext(patch("capture.pyserial.Serial")).return_value
        serial.read.return_value = b""
        self.enterContext(patch("capture.tqdm"))
        self.enterContext(patch("capture.time.monotonic", side_effect=[0, 0, 30]))
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "draw.bin"
            args = lsl_draw.parse_args(self.flags + ["--out", str(out), "--port", "mock"])
            with self.assertRaises(TimeoutError):
                lsl_draw.run(args, self.lsl)
            self.assertFalse(out.exists())
        serial.close.assert_called_once()
        self.check_pair(False, "draw_failed")

    def test_subscriber_alone_cannot_trigger_usb(self):
        args = lsl_draw.parse_args(self.flags + ["--out", "private.bin"])
        self.confirm.side_effect = ["", "no", EOFError()]
        for _ in range(3):
            with self.assertRaisesRegex(SystemExit, "cancelled"):
                lsl_draw.run(args, self.lsl)
        self.capture.assert_not_called()
        self.outlet.push_sample.assert_not_called()

    def test_subscriber_must_still_be_present_after_confirmation(self):
        args = lsl_draw.parse_args(self.flags + ["--out", "private.bin"])
        self.outlet.have_consumers.return_value = False
        with self.assertRaisesRegex(SystemExit, "disconnected"):
            lsl_draw.run(args, self.lsl)
        self.confirm.assert_called_once()
        self.capture.assert_not_called()
        self.outlet.push_sample.assert_not_called()
