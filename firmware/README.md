# QREG-2000 firmware

Run recipes from the repository root with Docker running. Install `just`
and `uv`, then read the [bring-up guide](../docs/BRING-UP.md) before
connecting power or writing flash.

| Board | Build command | Behaviour |
|---|---|---|
| Rev B | `just build revb` | Standard Rev B with five illuminated pips |
| Rev B, dark | `just build server` | Keeps the LED driver outputs off, including during self-test |
| Rev A | `just build reva` | Earlier board and conditioning pipeline |
| XIAO bench | `just build bench` | Bench without the face |
| XIAO bench with test pins | `just build benchpins` | Rev A features on bench pins |

`just build` defaults to Rev B. The [CMake project](kybos_qreg_idf/CMakeLists.txt)
defaults to Rev A when invoked directly. Always specify the profile and
use a separate build directory per profile. Output goes to
`kybos_qreg_idf/build/<profile>/` relative to this guide.

Run `just port` to check the selected device. Replace `build` with `flash`
only when ready to overwrite it. Check `just status` after startup.

## Code map

- [Board pins and feature switches](kybos_qreg_idf/main/kybos_pins.h)
- [Startup, commands and output arbitration](kybos_qreg_idf/main/kybos_qreg.c)
- [Capture and conditioning](kybos_qreg_idf/main/kybos_sampler.c)
- [Bluetooth](kybos_qreg_idf/main/kybos_ble.c) and [host protocol](../docs/PROTOCOL.md)
- [User interface](kybos_qreg_idf/main/kybos_ui.c) and [Rev B LED driver](kybos_qreg_idf/main/kybos_pips_pca.c)
- [Build defaults](kybos_qreg_idf/sdkconfig.defaults) and [firmware history](../docs/FIRMWARE-IDF.md)
