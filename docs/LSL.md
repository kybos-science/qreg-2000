# Optional QREG draw markers

Use this one-shot host command to align a draw with another Lab Streaming Layer (LSL) stream. The usual capture tools do not start an outlet or require pylsl.

## Test without hardware

Run from the repository root with uv and a working liblsl runtime. The optional pylsl package supplies the Python binding.

```sh
uv run --with pylsl host/lsl_draw.py --lsl --lsl-session run-01 --synthetic --wait 60
```

Select **Kybos.QREG** in LabRecorder and start recording within 60 seconds. Check for two markers about 250 ms apart. This test simulates the request and its completion. It opens no serial port, generates no random bytes and creates no capture file.

## Capture one USB draw

Connect one board. Use a new local filename and a new public run label for each execution.

```sh
uv run --with pylsl host/lsl_draw.py --lsl --lsl-session run-02 --out captures/run-02.bin
```

Add `--port` to select a specific serial port. The outlet waits up to 30 seconds by default for a subscriber. If none connects, the command exits before touching the board. Any subscriber can end this wait. Check that the intended recorder is running and type `DRAW` at the local prompt to start the USB draw. Without confirmation and a connected subscriber, the host exits before opening a port. Use a trusted network. The data read has a 30-second deadline checked between serial reads, separate from setup and status collection. The host opens the output in exclusive mode to protect existing files.

## Marker contract

The stream name is `Kybos.QREG`, type `Markers`, source ID `kybos.qreg.<session>`. Each irregularly timed sample is a single JSON string.

```json
{"schema":"kybos.events.v1","session":"run-02","source":"qreg","event":"draw_requested","seq":1,"synthetic":false,"bytes":8192}
```

- Sequence 1 marks the host request immediately before entering the capture routine.
- Sequence 2 marks `draw_completed` after the routine returns, including USB setup, settling, reading 8,192 conditioned bytes, status collection and local file output. It does not certify data quality. On a capture exception or interruption, the host attempts `draw_failed` and propagates the error.
- The LSL timestamps use the sending host’s local LSL clock. These boundaries cannot identify individual hardware sampling times. Treat a missing terminal marker as an incomplete trial. The byte count describes the requested size even when a trial fails.

The marker payload excludes raw bytes, file paths, port names, device identifiers, status and errors. The run label is public. Do not put personal information into it. LSL discovery may expose the computer’s hostname. A network subscriber can see the markers. Keep the local binary and recorded markers together under your study’s data policy.

Run the offline contract tests with `uv run python -m unittest discover -s host -p test_lsl_draw.py`.

## Benchmark the marker path

```sh
uv run --locked python host/benchmark_lsl.py
uv run --with pylsl python host/benchmark_lsl.py --lsl
```

The default benchmark measures JSON encoding of synthetic marker pairs offline. The optional second command advertises a separate benchmark stream on the lab network and verifies each synthetic sample with a local LSL subscriber. It reports the median and 95th percentile of elapsed time from encoding through reception. Neither test opens a device. These timings do not estimate USB capture or cross-machine latency.
