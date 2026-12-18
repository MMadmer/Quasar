// engine/sycl/include/quasar/kernels/window_limits.hpp
// SYCL-local window limits header (shadows engine/include/quasar/kernels/window_limits.hpp
// without modifying shared headers). Allows QUASAR_WINDOW_MAX_T up to 128 on Intel SYCL.
// Default remains 8 when QUASAR_VERIFY_MAX_T is unset.
#pragma once

#ifndef QUASAR_VERIFY_MAX_T
#define QUASAR_VERIFY_MAX_T 8
#endif

namespace quasar::kernels {

/// The window every 0.2.7 kernel was built for: windows of up to this many rows keep their instantiations.
inline constexpr int kVerifyNarrowT = 8;
/// The most rows one window can hold in this SYCL build (8, 12, 16, 32, 64 or 128).
inline constexpr int kWindowMaxT = QUASAR_VERIFY_MAX_T;
/// The most batch slots a single engine may hold under opt-in wide batching.
inline constexpr int kBatchMaxSlots = 64;

static_assert(kWindowMaxT == 8 || kWindowMaxT == 12 || kWindowMaxT == 16 ||
              kWindowMaxT == 32 || kWindowMaxT == 64 || kWindowMaxT == 128,
              "QUASAR_VERIFY_MAX_T is 8, 12, 16, 32, 64 or 128");

}  // namespace quasar::kernels
