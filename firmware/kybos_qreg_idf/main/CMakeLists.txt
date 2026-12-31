# SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
# SPDX-License-Identifier: Apache-2.0
idf_component_register(
    SRCS "kybos_qreg.c" "kybos_sampler.c" "kybos_ui.c" "kybos_ble.c"
         "kybos_hv.c" "kybos_pips_ledc.c" "kybos_pips_pca.c" "kybos_piezo.c"
    INCLUDE_DIRS ".")

if(KYBOS_PROFILE STREQUAL "reva")
    target_compile_definitions(${COMPONENT_LIB} PRIVATE KYBOS_REV_A)
elseif(KYBOS_PROFILE STREQUAL "revb")
    target_compile_definitions(${COMPONENT_LIB} PRIVATE KYBOS_REV_B)
elseif(KYBOS_PROFILE STREQUAL "server")
    target_compile_definitions(${COMPONENT_LIB} PRIVATE KYBOS_REV_B KYBOS_DARK)
elseif(KYBOS_PROFILE STREQUAL "benchpins")
    target_compile_definitions(${COMPONENT_LIB} PRIVATE KYBOS_REV_A KYBOS_BENCH_PINS)
elseif(KYBOS_PROFILE STREQUAL "bench")
    # no definitions: the plain bench profile is the default feature set
else()
    message(FATAL_ERROR "KYBOS_PROFILE must be reva, revb, server, bench or benchpins (got '${KYBOS_PROFILE}')")
endif()

# This firmware's correctness rests on integer widths and on which branch of a
# state machine runs. Warnings here are bugs; treat them that way.
#
# -Wconversion is deliberately NOT in this list. It fires inside IDF's own
# headers (riscv/csr.h's RV_READ_CSR, NimBLE's os_mbuf.h) which every
# translation unit pulls in, so enabling it would mean either a wall of
# -Wno-error escape hatches or wrapping upstream headers in pragmas. The
# narrowing conversions in our own code are written as explicit casts instead,
# which is what -Wconversion would have bought us here.
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Wshadow -Werror)
