#pragma once
// Opt-in experimental high-throughput prefill switch for RTX 30 (sm_86).
//
// Plain QUASAR_RTX30_Q4=1 (and QUASAR_RTX30_Q4_EXACT=1) activates ONLY 0-ULP
// bit-exact prefill speedups (mean KL = 0.000000, 100% top-1, 400/400 greedy parity).
// Setting QUASAR_RTX30_Q4_PF_EXP=1 alongside QUASAR_RTX30_Q4=1 (without _EXACT=1)
// opts into the reduced-precision / non-bitwise INT8 Tensor Core and PR 5/6/7
// prefill kernels whose Qwen4 MoE router-amplified 48-prompt KL exceeds 0.0015.

#include "quasar/core/rtx30_q4.hpp"
#include <cstdlib>

namespace quasar::prefill {

inline bool rtx30_q4_pf_exp(int device = -1) noexcept {
    const bool fast = (device >= 0) ? quasar::core::rtx30_q4_fast(device) : quasar::core::rtx30_q4_fast();
    if (!fast) return false;
    return quasar::core::rtx30_q4_env_sub("QUASAR_RTX30_Q4_PF_EXP", false);
}

}  // namespace quasar::prefill
