# SPDX-FileCopyrightText: 2026 the Kybos QREG-2000 authors
# SPDX-License-Identifier: Apache-2.0
cmake_minimum_required(VERSION 3.16)

# Board profile. See main/kybos_pins.h for what each one means.
#
#   idf.py -DKYBOS_PROFILE=reva      build   # rev A product board (default)
#   idf.py -DKYBOS_PROFILE=revb      build   # rev B product board
#   idf.py -DKYBOS_PROFILE=bench     build   # plain XIAO bench, no face
#   idf.py -DKYBOS_PROFILE=benchpins build   # rev A features on XIAO hardware
#
# Profiles differ in compile definitions only, so switching one requires a
# fullclean (or a separate -B build dir) — `just build` handles that.
set(KYBOS_PROFILE "reva" CACHE STRING "Board profile: reva | revb | server | bench | benchpins")
set_property(CACHE KYBOS_PROFILE PROPERTY STRINGS reva revb server bench benchpins)

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(kybos_qreg)
