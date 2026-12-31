# Cleanup audit — 2026-08-30

**Scope: over-engineering only.** What can be deleted, shortened, or replaced
by something the standard library or the platform already ships. Not bugs, not
security, not speed. **Nothing here has been applied** — this is a list.

**Nothing here blocks the fab order.** Not one finding touches
`schematics/qreg.kicad_pcb`, `qreg.kicad_sch`, or `production/`. Every item is
in the tooling that surrounds the board, not in the board. Send the order, then
cut.

Rev A documents are out of scope by an earlier ruling and are not proposed for
deletion anywhere below.

---

## The short version

The repo is not bloated with *code*. It is 22,613 lines of source, and about
**8,000 of those lines are prose** — comments and docstrings, 29% of the Python,
43% of the `Justfile`, and **59% of `case.scad`**. Most of that prose is worth
keeping: it says why a check exists and which silent failure it was written to
catch. But a large slice of it is a **changelog** — "this used to be one line",
"CORRECTED A THIRD TIME", "fixed 2026-08-28" — and that belongs in `git log`,
which already has it.

The second theme is **one-shot scripts that have already run**. Eight board
surgeries, two figure generators, one corridor sweep. They did their job, the
result is on the board or in a document, and most of them physically refuse to
run a second time. Three of them are genuinely worth keeping as a record. One is
simply dead.

The third theme is **belt-and-braces that only has a belt**: a `fitcheck` recipe
that cannot fail, a DRC pass that re-reads a strict subset of the DRC pass that
follows it, a 238-line placement table kept in sync with the board by a
114-line test — when the board is the placement table.

---

## The one-shot board surgeries, classified

The repo's doctrine is that the routed `.kicad_pcb` is truth and
`route_pipeline.sh` must never run again. That doctrine decides this table.

| Script | Class | Why |
|---|---|---|
| `restore_qreg_pro.py` | **(a) needed — and live today** | Not a one-shot at all. `just pcb-verify` runs it with `--check` as its first gate, and every pipeline step calls it after `SaveBoard`. Keep untouched |
| `stitch_qreg.py` | **(a) needed to rebuild** | Finish step of `route_pipeline.sh`. A fresh route chops the GND pours into islands every time; this is what re-connects them |
| `fix_finepitch_shorts.py` | **(a) needed to rebuild** | Finish step. Four intra-package links the autorouter will never make. Correctly labelled NOT IDEMPOTENT — it must run exactly once per route |
| `hand_routes.py` | **(a) needed to rebuild** | Finish step, and **six live paths** (N_AV ×3, N_REF ×3) that keep two sub-millivolt nodes on F.Cu with a solid return beneath. A re-route would not reproduce them. Its "EMPTY, and that is the right outcome" comment block is stale — it describes the file as it was before those paths were added |
| `add_vbus_efuse.py` | **(b) record of a past edit** | Applied 2026-08-29 (commit `ae05c8f`); U12 is on the board. It matches track segments by exact endpoint and raises `SystemExit` if any is missing — and those cuts are made, so a re-run aborts before writing |
| `fix_vbus_sw_hole_pair.py` | **(b) record of a past edit** | Applied 2026-08-29 (commit `fe43f6b`). Requires all four targets to match to 1e-4 mm and exits 2 with `REFUSING:` otherwise; the via it deletes is already gone |
| `add_prefab_pads.py` | **(b) record of a past edit** | Applied 2026-08-29/30. TP14/TP15, both `NO SCREW` legends and the `rev B` title block are all in `qreg.kicad_pcb`. All-or-nothing with exact matching, so it cannot run again |
| `lift_plane_tracks.py` | **(c) dead** | Says so itself: "UNREFERENCED — not called by `route_pipeline.sh` and not in the Justfile". No caller anywhere. `audit_plane.py`, which `just pcb-verify` runs, is the read-only check for the same condition |

**The finding inside the finding.** The three (b) records cannot be part of a
rebuild *by construction*: step 1 of `route_pipeline.sh` is
`gen_qreg_pcb.py --force`, which throws the routed board away — taking the
eFuse, the hole-pair fix and the pre-fab pads with it. So "the board is
rebuildable from source" is already not true, and these three files are the
evidence. That is not a reason to delete them; it is a reason to say so once, in
`route_pipeline.sh`'s banner, instead of implying otherwise.

---

## Ranked findings — biggest cut first

```
delete: the changelog prose in the Justfile — "THE HOLE THIS CLOSES", "this used to be one line", "CORRECTED A THIRD TIME", 16 date-stamped narrative comments. Nothing; git log already holds it. Keep the sentence that says what the check asserts, drop the paragraph that says what it used to assert. [Justfile — 487 of 1,127 lines are comments; ~250 are history]
delete: docs/gen_stage8_figs.py, whole file. Nothing — its SVGs are already inlined in archive/docs/bench-guide.html, docs/fig8.svg and fig9.svg do not exist, and fig10()–fig13() are defined AFTER the __main__ block so they are unreachable even when it runs. The rev A guide itself is untouched. [docs/gen_stage8_figs.py — 623]
shrink: the changelog half of case.scad's comments — 1,697 comment lines against 1,058 of code, including entries like "this list said six and omitted the keycap gap coupon until 2026-08-29". enclosure/SPEC.md is the document of record for every one of those arguments; leave the coordinate conventions and the interface notes, cut the dated corrections. [enclosure/case.scad — ~400]
yagni: gen_qreg_pcb.py's 238-line PLACE table and the 114-line test that keeps it honest. Have the generator read placement from qreg.kicad_pcb, which is already truth — the table exists only because the generator carries a copy of the board, and the test exists only because the copy goes stale. ~20 lines replace 352. [schematics/gen_qreg_pcb.py:239 + schematics/test_place_matches_board.py — 352]
delete: schematics/audit_route_corridor.py, whole file. Nothing — it is a pre-flight sweep for seating the five test pads, those pads are on the board, and DRC now covers them. Its only references are prose in production/README.md and a docstring. [schematics/audit_route_corridor.py — 251]
delete: the bench-schematic half of gen_bench_sch.py, and the generated schematics/kybos_bench.kicad_sch. Nothing reads the generated .kicad_sch; archive/docs/bench-guide.html cites only kybos_bench.net and .svg, which are hand-authored and stay. KEEP the six helpers (LIB_DIR, block, extract_symbol, flatten, pin_map, parse) — gen_qreg_sch.py imports them and is live. [schematics/gen_bench_sch.py:32-171,255-350 — ~230 + a 102 KB artifact]
delete: the `plug-sheet` and `hairline` decision recipes and tools/contact_sheet.py. Nothing — both decisions are made and recorded in the recipes themselves ("THE BUTTON YOU CHOSE", "DECIDED 2026-08-29: the middle one ships"), the PNGs are committed, and contact_sheet.py has no other caller. Also removes the pillow dependency. [Justfile:557-618 + tools/contact_sheet.py — 176, -1 dep]
shrink: pcb-verify's first DRC pass. One `--severity-all` run, one parser. Measured on the JSON already on disk: /tmp/kybos-drc.json holds 17 violations, all severity `error`, with the same 2 unconnected_items as /tmp/kybos-drc-all.json's 419 — the error report is a filtered subset and every violation carries a `severity` field. Move the U1 / SW3+H4 assertions into the second block. Halves the DRC runtime too. [Justfile:786-891 — ~85]
yagni: tools/render.py flags nothing passes — --glow --exposure --brightness --mood --focus --aspect --rig-az --nolights --transparent, plus --solo/--bleed and --print-texture (a study the owner ruled against 2026-08-28). The Justfile passes only --view --out --samples --width --parts. Hard-code what the VIEWS table already carries. [tools/render.py:152-154,216-296,387-427 — 67]
delete: host/intervals.py, whole file. host/prexor.py (`just prexor`) does strictly more on better input — it reads the .sr directly where intervals.py needs a ~400 MB CSV export, and its rFFT-vs-local-background test is a superset of the fixed-frequency comb test. archive/docs/bench-guide.html already pastes the source inline. [host/intervals.py — 72]
delete: the `fitcheck` recipe. `just gates`, which runs fitcheck under the shipping configuration on every seat with a real exit code. `fitcheck` runs the DEFAULT configuration (not cap_style="tight", not sw3_prop=true), pipes to `grep -i volume || true`, and therefore cannot fail. Zero mentions outside the Justfile. [Justfile:454-461 — 8]
shrink: three hand-rolled readers of the same `(footprint … (at x y rot) (pad …))` block. One shared board-reader module: verify_fab_package.board_footprints() is already the superset, and u1_edge_pad_centres() re-does its rotation maths 80 lines later. [schematics/verify_fab_package.py:141,227 + gen_production.py:283 — 46]
yagni: enclosure/render_views.sh's 5-style keycap loop (15 renders) and the eight `sw3_prop=false` call-site flags. The keycap ruling shipped "tight" and no doc names any of the 15 files; the script's own comment says A1' landed so both branches of sw3_prop are the same point. [enclosure/render_views.sh:82-262 — 23 + 15 PNGs]
shrink: audit_netlist.py's inline regex parser of qreg.net. `from dt_lib import Netlist`; use `nl.pin_net` — dt_lib already refuses to run on a netlist it cannot parse, which the inline copy does not. [schematics/audit_netlist.py:117-123 — 7]
shrink: `stl-check`, which is `just stl`'s own last line minus the manifest assertion. Fold into a note in `stl`; zero mentions anywhere outside the Justfile. [Justfile:462-465 — 4]
delete: flags and branches nothing ever passes — gen_production `--allow-tbd`, gen_via_fill_drl `--inject-1/2`, audit_analog_core `--self-test`, validate `--no-onod`, capture's 150/200 kHz RATE_CMDS ("Experimental, uncharacterised"), contact_sheet `--cols/--pane-width`, render_floorplan's argv, dt_lib `Netlist.present()` and `Suite.report(quiet=)`, gen_production's unreachable 4th sourcing branch, verify_fab_package's dead `EXPECTED_DIELECTRICS_MM is None` arm. [various — ~60]
yagni: `just watch ble`. Nothing — the Justfile header and README both advertise it, and host/monitor.py:383 exits with "BLE monitoring is not implemented yet". Drop the flag and the branch, or stop advertising it. [host/monitor.py:365,383-386 + Justfile:9 — 7]
stdlib: five hand-rolled routines. monitor.py's 256-entry popcount table → `np.unpackbits(arr).sum()` (the same file calls unpackbits 130 lines later); prexor.py's line-scrape of the srzip metadata member → `configparser` (it is an INI file); purity.py's chi-square → `scipy.stats.chisquare`; stlcheck.py's argv dispatch → `argparse`, and its `signed_volume()` → the `vol` that `check()` already accumulates. [host/*.py — 27]
shrink: three copies of "read n bytes with a timeout" and two of the USB open/rate/settle preamble in host/. One `open_stream()` and one `read_exact()` in capture.py, imported by monitor.py and selftest.py — monitor's own docstring already says it works "exactly like capture.py's capture_usb()". [host/capture.py:115,143 + monitor.py:101 + selftest.py:109 — 20]
delete: the ⚰️ DEAD legend row in the README's repository layout. Nothing — the legend defines four categories and this one has zero members in either table below it. [README.md:212 — 1]
```

`net: -2,600 lines, -1 dep possible.`

---

## Two things deliberately NOT proposed

**The long "why this check exists" comments are not the target.** The ones that
name the exact silent failure a gate was added to catch — the 0.0184 mm via
pair, the ERC severity filter, the empty tray that passed every fitcheck — are
documentation earning its keep. What is being cut is the *dated correction
history* wrapped around them.

**The two firmwares stay.** `firmware/kybos_qreg/` (Arduino, firmware of record)
and `firmware/kybos_qreg_idf/` (ESP-IDF) are the largest true duplication in the
repo — same protocol, same conditioning, two implementations. That is a
deliberate product decision documented in `docs/FIRMWARE-IDF.md`, and it is not
a cleanup question.

## One thing worth a decision, not a cut

`schematics/gen_bench_sch.py:28` reaches into
`~/.claude/plugins/cache/kicad-happy/.../scripts` for `sexp_parser`, and
`gen_qreg_sch.py` — the live source of the schematic — imports through it. A
bare clone cannot regenerate the schematic without that plugin cache present.
Either vendor `sexp_parser.py` into `schematics/`, or declare it. It is one
file.
