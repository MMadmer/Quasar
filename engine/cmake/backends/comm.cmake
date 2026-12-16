# cmake/backends/comm.cmake - src/comm: expert-parallel dispatch with one copy per destination card (QUASAR_UNIEP_MULTICAST),
# the fixed-slot combine and the comm -> comp task cursor (QUASAR_UNIEP_COMM_COMP).  Nothing here is linked into an engine
# binary: the engine includes the header-only planner (src/comm/uniep.hpp) behind its switch, and these targets are its tests.
#
#   test_uniep_multicast_determinism  CPU only: the Stirling arithmetic, measured dispatch plans, combine determinism, task order
#   quasar_comm_gpu                   CUDA: src/comm/uniep_kernels.cu
#   test_uniep_multicast_gpu          CUDA: one or two cards; exit 77 (a stated skip) without a device
#
# Called from CMakeLists.txt after quasar_mgpu().
macro(quasar_comm)
  if(QUASAR_BUILD_TESTS)
    add_executable(test_uniep_multicast_determinism tests/comm/test_uniep_multicast_determinism.cpp)
    target_include_directories(test_uniep_multicast_determinism PRIVATE include)
    target_compile_features(test_uniep_multicast_determinism PRIVATE cxx_std_20)
    add_test(NAME test_uniep_multicast_determinism COMMAND test_uniep_multicast_determinism)
    set_tests_properties(test_uniep_multicast_determinism PROPERTIES TIMEOUT 300)
  endif()
  if(QUASAR_ENABLE_CUDA AND NOT QUASAR_HIP_GFX906)
    add_library(quasar_comm_gpu STATIC src/comm/uniep_kernels.cu)
    target_include_directories(quasar_comm_gpu PRIVATE ${_quasar_gpu_include_directories})
    target_link_libraries(quasar_comm_gpu PUBLIC ${_quasar_gpu_runtime_target})
    if(QUASAR_BUILD_TESTS)
      add_executable(test_uniep_multicast_gpu tests/comm/test_uniep_multicast_gpu.cu)
      target_include_directories(test_uniep_multicast_gpu PRIVATE ${_quasar_gpu_include_directories})
      target_link_libraries(test_uniep_multicast_gpu PRIVATE quasar_comm_gpu)
      add_test(NAME test_uniep_multicast_gpu COMMAND test_uniep_multicast_gpu)
      set_tests_properties(test_uniep_multicast_gpu PROPERTIES TIMEOUT 600 SKIP_RETURN_CODE 77)
    endif()
  endif()
endmacro()
