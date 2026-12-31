# Rev B electronics

Open [qreg.kicad_pro](qreg.kicad_pro) in KiCad 10. The
[schematic](qreg.kicad_sch), [routed board](qreg.kicad_pcb) and
[design rules](qreg.kicad_dru) describe the product. Files prefixed
`kybos_bench` describe the separate bench setup.

Keep the local [symbols](kybos.kicad_sym), [footprints](footprints/),
[symbol table](sym-lib-table) and [footprint table](fp-lib-table)
alongside the project. The board controls physical placement. Consult the
[mechanical interface](../docs/REVB-INTERFACE.md) before changing any
mounting hole, switch or connector.

## Check a design

From the repository root, `just pcb-verify` checks the board and schematic.
`just fab-verify` checks the existing manufacturing packages. See the
[build prerequisites](../README.md#quickstart) and
[manufacturing guide](../production/README.md).

For `just design-tests` and `just design-tests-inject`, first install the
[six pinned vendor datasheets](../docs/datasheets/README.md). These tests
require exact PDF revisions and fail if any are missing or changed.

The [PCBWay release](../production/pcbway/) records the ordered design.
Changes to the board can affect both the fabrication outputs and the
[enclosure](../enclosure/README.md). Run `just occupants` to regenerate
the enclosure component geometry after a placement change and inspect
the diff before printing.

## Before running a generator

Several scripts overwrite hand-routed copper or schematic files in place.
Review the [list of destructive operations](../README.md#repository-layout)
and use a disposable worktree for experiments. Opening or inspecting the
checked-in design requires no generation step.
