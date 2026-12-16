# cmake/backends/mgpu.cmake - quasar_mgpu, the shared multi-GPU layer (PLAN-MULTIGPU.md section 3), phase P0: nothing in the engine calls it yet.
#
#   quasar_mgpu_core   CPU only, no GPU header: the topology data model (DeviceSet, JSON), the placement planner, the transport choice, PCIe/sysfs reading.
#                      Built wherever tests are built or a GPU backend is on; its unit tests need no GPU and run on any CPU runner.
#   quasar_mgpu        GPU builds (CUDA, and HIP through the hip_compat shim): DeviceGuard, the topology probe, the peer-copy and host-staged transports.
#   quasar-topo        the probe as a program (`quasar topo --json` in the Terminal runs it).
#
# Called from CMakeLists.txt after quasar_cpu_tests(); `_quasar_gpu_runtime_target` / `_quasar_gpu_include_directories` are set by then.
macro(quasar_mgpu)
  if(QUASAR_BUILD_TESTS OR QUASAR_ENABLE_CUDA OR QUASAR_ENABLE_HIP)
    add_library(quasar_mgpu_core STATIC
      src/mgpu/device_set.cpp src/mgpu/placement.cpp src/mgpu/transport_choice.cpp src/mgpu/pcie_link.cpp)
    target_include_directories(quasar_mgpu_core PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
    target_compile_features(quasar_mgpu_core PUBLIC cxx_std_20)
    target_link_libraries(quasar_mgpu_core PUBLIC quasar_warnings ${CMAKE_DL_LIBS})
  endif()

  if(QUASAR_BUILD_TESTS)
    foreach(_t device_set_test placement_test transport_choice_test pcie_link_test)
      add_executable(mgpu_${_t} tests/mgpu/${_t}.cpp)
      target_link_libraries(mgpu_${_t} PRIVATE quasar_mgpu_core)
      add_test(NAME mgpu_${_t} COMMAND mgpu_${_t})
      set_tests_properties(mgpu_${_t} PROPERTIES TIMEOUT 120)
    endforeach()
  endif()

  if(QUASAR_ENABLE_CUDA OR QUASAR_ENABLE_HIP)
    add_library(quasar_mgpu STATIC
      src/mgpu/device_guard.cpp src/mgpu/probe.cpp src/mgpu/probe_kernels.cu src/mgpu/transport_rt.cpp)
    target_include_directories(quasar_mgpu PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include PRIVATE ${_quasar_gpu_include_directories})
    target_link_libraries(quasar_mgpu PUBLIC quasar_mgpu_core ${_quasar_gpu_runtime_target})

    add_executable(quasar-topo src/mgpu/topo_main.cpp)
    quasar_utf8_manifest(quasar-topo)
    target_link_libraries(quasar-topo PRIVATE quasar_mgpu)

    # GPU tests: a stated skip (exit 77) on a machine with too few devices, never a silent pass
    if(QUASAR_BUILD_TESTS)
      foreach(_t device_guard_test probe_test transport_test)
        add_executable(mgpu_${_t} tests/mgpu/${_t}.cpp)
        target_include_directories(mgpu_${_t} PRIVATE ${_quasar_gpu_include_directories})
        target_link_libraries(mgpu_${_t} PRIVATE quasar_mgpu)
        add_test(NAME mgpu_${_t} COMMAND mgpu_${_t})
        set_tests_properties(mgpu_${_t} PROPERTIES TIMEOUT 300 SKIP_RETURN_CODE 77)
      endforeach()
    endif()
  endif()
endmacro()
