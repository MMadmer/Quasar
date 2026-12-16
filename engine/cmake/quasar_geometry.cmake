# cmake/quasar_geometry.cmake - choose the model shape the kernels are compiled for (include/quasar/core/geometry.hpp).
#
#   -DQUASAR_GEOMETRY=<name>        include/quasar/core/geometries/<name>.hpp   (default: flash_next)
#   -DQUASAR_GEOMETRY_FILE=<path>   any geometry header, for a shape that is not in the tree yet (day one of a new model)
#
# With neither set (or QUASAR_GEOMETRY=flash_next) nothing is added: no include directory, no definition, so the compile
# commands are the ones the build had before shapes were selectable.  Otherwise a one-line header
# <build>/quasar_geometry/quasar/core/geometry_selected.hpp names the chosen file and its directory goes first on the include
# path (geometry.hpp picks it up with __has_include).  Included by CMakeLists.txt, metal/CMakeLists.txt and sycl/CMakeLists.txt
# before any target is declared.
set(QUASAR_GEOMETRY "flash_next" CACHE STRING "model shape the kernels are compiled for: a header in include/quasar/core/geometries")
set(QUASAR_GEOMETRY_FILE "" CACHE FILEPATH "a geometry header outside the tree (overrides QUASAR_GEOMETRY)")

get_filename_component(_quasar_geo_root "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE)
set(_quasar_geo_dir "${_quasar_geo_root}/include/quasar/core/geometries")
file(GLOB _quasar_geo_all RELATIVE "${_quasar_geo_dir}" "${_quasar_geo_dir}/*.hpp")
string(REGEX REPLACE "\.hpp" "" _quasar_geo_names "${_quasar_geo_all}")
list(SORT _quasar_geo_names)

set(_quasar_geo_header "")
if(QUASAR_GEOMETRY_FILE)
  if(NOT EXISTS "${QUASAR_GEOMETRY_FILE}")
    message(FATAL_ERROR "QUASAR_GEOMETRY_FILE=${QUASAR_GEOMETRY_FILE} does not exist")
  endif()
  get_filename_component(_quasar_geo_header "${QUASAR_GEOMETRY_FILE}" ABSOLUTE)
  get_filename_component(_quasar_geo_label "${QUASAR_GEOMETRY_FILE}" NAME_WE)
elseif(NOT QUASAR_GEOMETRY STREQUAL "flash_next")
  if(NOT EXISTS "${_quasar_geo_dir}/${QUASAR_GEOMETRY}.hpp")
    string(REPLACE ";" ", " _quasar_geo_list "${_quasar_geo_names}")
    message(FATAL_ERROR "QUASAR_GEOMETRY=${QUASAR_GEOMETRY}: no include/quasar/core/geometries/${QUASAR_GEOMETRY}.hpp (have: ${_quasar_geo_list})")
  endif()
  set(_quasar_geo_header "${_quasar_geo_dir}/${QUASAR_GEOMETRY}.hpp")
  set(_quasar_geo_label "${QUASAR_GEOMETRY}")
endif()

# The looped-core adapter (--loop-adapter, the owner's Qwen4-35B-A3B-Loop.safetensors, community #7673) is compiled into the q4_lite shape only:
# every other build (Flash-Next, Qwen3.6, Ling, Hy4, Inkling, SYCL ...) compiles the text it had before the adapter (QUASAR_WITH_LOOP undefined).
set(QUASAR_WITH_LOOP_BUILD OFF)
if(NOT QUASAR_GEOMETRY_FILE AND QUASAR_GEOMETRY STREQUAL "q4_lite")
  set(QUASAR_WITH_LOOP_BUILD ON)
  add_compile_definitions(QUASAR_WITH_LOOP=1)
  message(STATUS "quasar: looped-core adapter compiled in (QUASAR_WITH_LOOP)")
endif()

# The Qwen4-35B-A3B decode / prefill speed-ups (include/quasar/core/q4_opt.hpp, ported from alesha-pro/Quasar qwen4-opt): the q4_lite shape only,
# every other build compiles the text it had before (QUASAR_Q4_OPT undefined).  QUASAR_Q4_OPT=0 in the environment switches them off at run time.
# Enabled on CUDA and HIP builds.  On HIP the macro is there only for the QUASAR_RDNA23 cards: q4_opt_enabled() is rdna23_active() there (an RX 7900 XT /
# RX 6700 XT with QUASAR_RDNA23=1), and the compile-time-only 2048-wide reads (native_bf16.cu, verify_kernels.cu) ask it through their `fast` bits, so
# every other AMD card runs the text a build without the macro ran (0.1.75.1).  Metal / SYCL / CPU-only q4_lite builds keep it off
# (native_router.cu is CUDA/HIP-only: a Metal q4_lite build with the macro on failed to link, found by the final pass on 507f1b34b2).
if(NOT QUASAR_GEOMETRY_FILE AND QUASAR_GEOMETRY STREQUAL "q4_lite" AND (QUASAR_ENABLE_CUDA OR QUASAR_ENABLE_HIP))
  add_compile_definitions(QUASAR_Q4_OPT=1)
endif()
# SpecMoEOff++ PLE batch reads (PleTable::issue_batch_raw / collect_batch_raw, the 256-row stack path of PleReader::issue): the q4_lite shape only,
# on every backend.  Every other build (Flash-Next, Hy4-Flash GGUF, Ling, Inkling ...) compiles ngram.cpp, ngram.hpp and ple_reader.cpp as they were
# before (QUASAR_Q4_PLE_BATCH_BUILD undefined: PleReader keeps its 64-row stack path).
if(NOT QUASAR_GEOMETRY_FILE AND QUASAR_GEOMETRY STREQUAL "q4_lite")
  add_compile_definitions(QUASAR_Q4_PLE_BATCH_BUILD=1)
endif()
# Strix Halo (owner/gpu-strixhalo-q4): -DQUASAR_HALO_Q4_BUILD=ON lets q4_opt_enabled() ask the Strix Halo switch (include/quasar/core/halo_q4.hpp) on a HIP q4_lite build
# (QUASAR_Q4_OPT itself is already defined for every HIP q4_lite build above).  OFF by default: every build without it compiles the text it had.  With it ON nothing
# changes at run time either until QUASAR_HALO_Q4=1 is set on a Strix Halo (gfx1151, 40 CUs, integrated); every other card refuses the switch, and the
# compile-time-only 2048-wide reads of native_bf16.cu / verify_kernels.cu stay off on it (the fast bit comes from q4_opt_enabled()).
option(QUASAR_HALO_Q4_BUILD "HIP q4_lite: compile the Strix Halo (gfx1151) Qwen4 speed paths (run-time switch QUASAR_HALO_Q4=1, off by default)" OFF)
if(QUASAR_HALO_Q4_BUILD AND NOT QUASAR_GEOMETRY_FILE AND QUASAR_GEOMETRY STREQUAL "q4_lite" AND QUASAR_ENABLE_HIP)
  add_compile_definitions(QUASAR_HALO_Q4_BUILD=1)
  message(STATUS "quasar: Strix Halo Qwen4 paths compiled in (QUASAR_HALO_Q4_BUILD; run-time switch QUASAR_HALO_Q4=1)")
elseif(QUASAR_HALO_Q4_BUILD)
  message(STATUS "quasar: QUASAR_HALO_Q4_BUILD ignored (it applies to -DQUASAR_ENABLE_HIP=ON -DQUASAR_GEOMETRY=q4_lite only)")
endif()

# Qwen4 .strata experts on the main engine (Q4S: Q4sExpertSource, the q4s_* GPU kernels, the Q4S CPU rows, layout v6, MTP.strata), the q4_lite
# shape of the CUDA and HIP engines only (QUASAR_HAVE_Q4S).  Every other build - Flash-Next and the other shapes, Metal, CPU-only - compiles the
# text it had before: no q4lite sources, no zstd, no .strata reader, no q4s_expert.cu, and the shared files' Q4S code is compiled out.
# engine/sycl sets the same definition from its own QUASAR_SYCL_Q4S (sycl/CMakeLists.txt).  -DQUASAR_Q4S=OFF leaves it out of a q4_lite build.
option(QUASAR_Q4S "CUDA / HIP q4_lite builds: compile the Qwen4 .strata (Q4S) expert route of the main engine" ON)
set(QUASAR_HAVE_Q4S_BUILD OFF)
if(QUASAR_Q4S AND NOT QUASAR_GEOMETRY_FILE AND QUASAR_GEOMETRY STREQUAL "q4_lite" AND
   (QUASAR_ENABLE_CUDA OR QUASAR_ENABLE_HIP OR QUASAR_HIP_GFX906))
  set(QUASAR_HAVE_Q4S_BUILD ON)
  add_compile_definitions(QUASAR_HAVE_Q4S=1)
  message(STATUS "quasar: Qwen4 .strata (Q4S) expert route compiled in (QUASAR_HAVE_Q4S)")
endif()

if(_quasar_geo_header)
  set(_quasar_geo_out "${CMAKE_BINARY_DIR}/quasar_geometry")
  file(MAKE_DIRECTORY "${_quasar_geo_out}/quasar/core")
  file(WRITE "${_quasar_geo_out}/quasar/core/geometry_selected.hpp.tmp"
       "// written by cmake/quasar_geometry.cmake: the shape this build is compiled for\n#pragma once\n#include \"${_quasar_geo_header}\"\n")
  configure_file("${_quasar_geo_out}/quasar/core/geometry_selected.hpp.tmp" "${_quasar_geo_out}/quasar/core/geometry_selected.hpp" COPYONLY)
  include_directories(BEFORE "${_quasar_geo_out}")
  # --kv fp8 (include/quasar/kernels/kv_fp8.hpp) is compiled into the non-default geometries only: the Flash-Next kernels stay the text they were
  add_compile_definitions(QUASAR_KV_FP8=1)
  set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${_quasar_geo_header}")
  message(STATUS "quasar: compiled geometry ${_quasar_geo_label} (${_quasar_geo_header})")
else()
  message(STATUS "quasar: compiled geometry flash_next (default)")
endif()
