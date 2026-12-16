# cmake/backends/bridge.cmake - quasar_bridge: Quasar Cache Bridge (include/quasar/bridge/q4_cache_bridge.hpp), the hybrid
# KV / GDN / QSA-indexer cache translator between two model geometries, and its `.strata-bridge` weight container.
#
#   quasar_bridge           portable C++20 library, no GPU dependency; with CUDA on (and not HIP) it also compiles
#                           src/bridge/q4_cache_bridge_cuda.cu (the batched GDN-state GEMMs) and defines
#                           QUASAR_BRIDGE_HAVE_CUDA for its users.  Opt-in: no engine binary links it.
#   test_q4_cache_bridge    unit tests (container, head pairing, RoPE, identity, GDN timing, needle retention,
#                           multi-turn segments); registered with ctest when QUASAR_BUILD_TESTS is on.
#
# Built when QUASAR_BUILD_TESTS or QUASAR_BUILD_BRIDGE is on.  Call quasar_bridge() after the CUDA toolchain is set up
# (next to quasar_mgpu()).  The paths are taken from this file's location, so the macro also works from a harness
# project that includes this file directly.
set(_quasar_bridge_root "${CMAKE_CURRENT_LIST_DIR}/../..")
option(QUASAR_BUILD_BRIDGE "Build quasar_bridge (hybrid cache translator) without the tests" OFF)

macro(quasar_bridge)
  if(QUASAR_BUILD_TESTS OR QUASAR_BUILD_BRIDGE)
    add_library(quasar_bridge STATIC ${_quasar_bridge_root}/src/bridge/q4_cache_bridge.cpp)
    target_include_directories(quasar_bridge PUBLIC ${_quasar_bridge_root}/include)
    target_compile_features(quasar_bridge PUBLIC cxx_std_20)
    if(TARGET quasar_warnings)
      target_link_libraries(quasar_bridge PRIVATE quasar_warnings)
    endif()
    find_package(Threads)
    if(Threads_FOUND)
      target_link_libraries(quasar_bridge PUBLIC Threads::Threads)
    endif()
    set(_quasar_bridge_cuda OFF)
    if(QUASAR_ENABLE_CUDA AND NOT QUASAR_ENABLE_HIP AND NOT QUASAR_HIP_GFX906 AND CMAKE_CUDA_COMPILER)
      if(NOT TARGET CUDA::cudart)
        find_package(CUDAToolkit QUIET)
      endif()
      if(TARGET CUDA::cudart)
        set(_quasar_bridge_cuda ON)
      endif()
    endif()
    if(_quasar_bridge_cuda)
      target_sources(quasar_bridge PRIVATE ${_quasar_bridge_root}/src/bridge/q4_cache_bridge_cuda.cu)
      set_source_files_properties(${_quasar_bridge_root}/src/bridge/q4_cache_bridge_cuda.cu PROPERTIES LANGUAGE CUDA)
      set_target_properties(quasar_bridge PROPERTIES CUDA_STANDARD 20 CUDA_STANDARD_REQUIRED ON)
      target_compile_definitions(quasar_bridge PUBLIC QUASAR_BRIDGE_HAVE_CUDA=1)
      target_link_libraries(quasar_bridge PUBLIC CUDA::cudart)
    endif()
  endif()

  if(QUASAR_BUILD_TESTS)
    add_executable(test_q4_cache_bridge ${_quasar_bridge_root}/tests/bridge/test_q4_cache_bridge.cpp)
    target_link_libraries(test_q4_cache_bridge PRIVATE quasar_bridge)
    if(TARGET quasar_warnings)
      target_link_libraries(test_q4_cache_bridge PRIVATE quasar_warnings)
    endif()
    add_test(NAME test_q4_cache_bridge COMMAND test_q4_cache_bridge)
    set_tests_properties(test_q4_cache_bridge PROPERTIES TIMEOUT 600)
  endif()
endmacro()
