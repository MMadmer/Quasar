// include/quasar/core/halo_q4.hpp - the Strix Halo (gfx1151) Qwen4-35B-A3B switch of the `quasar` GGUF engine (Engine A).
//
//   QUASAR_HALO_Q4=1         the Strix Halo speed paths of the q4_lite build (owner/gpu-strixhalo-q4, HANDOFF.md).  Off by default.
//   QUASAR_HALO_Q4_EXACT=1   with QUASAR_HALO_Q4=1: only the parts whose greedy output is bitwise the switch-off engine's (the fast,
//                            lossy parts stay off).  Ignored without QUASAR_HALO_Q4=1.
//
// The switch takes effect only on the card it was built for: EVERY visible HIP device must be a Strix Halo (gcnArchName gfx1151,
// 40 compute units, hipDeviceAttributeIntegrated == 1: the Radeon 8060S of the Ryzen AI Max+ 395).  Anything else (a discrete RDNA3
// gfx1100, a 32-CU gfx1151, a box that also holds a discrete card, a CUDA / Metal / SYCL build) refuses it with one line on stderr and
// runs the engine exactly as without it.  Header-only; the decision is made once per process, at first use (after the HIP runtime is up).
//
// Every caller writes the new path NEXT to the old one:  if (quasar::core::halo_q4_active()) new_variant(...); else old_path(...);
#pragma once

#include <cstdio>
#include <cstdlib>

#include "quasar/core/halo_env.hpp"

#if defined(QUASAR_USE_HIP) && !defined(QUASAR_HIP_GFX906)
#include <cuda_runtime.h>   // the HIP build's compat header (include/quasar/hip_compat)
#include "quasar/kernels/gfx_arch.hpp"
#endif

namespace quasar::core {

/// QUASAR_HALO_Q4 / QUASAR_HALO_Q4_EXACT as written: off when unset, empty, "0", "false", "off" or "no"; anything else is on (halo_env.hpp, the rule of every reader)
inline bool halo_q4_env(const char* name) { return halo_env_truthy(std::getenv(name)); }

/// Was the switch asked for (QUASAR_HALO_Q4=1)?  Says nothing about the card.
inline bool halo_q4_requested() {
    static const bool r = halo_q4_env("QUASAR_HALO_Q4");
    return r;
}

#if defined(QUASAR_USE_HIP) && !defined(QUASAR_HIP_GFX906)
/// Is HIP device `dev` a Strix Halo (gfx1151 + 40 CUs + integrated)?  Pure query, no message.
inline bool halo_q4_card(int dev) {
    cudaDeviceProp p{};
    if (cudaGetDeviceProperties(&p, dev) != cudaSuccess) { (void) cudaGetLastError(); return false; }
    // Windows HIP reports RDNA 3.5 WGPs (20 WGPs = 40 CUs on Radeon 8060S); Linux ROCm reports 40 CUs (8050S is 16 WGPs / 32 CUs).
#if defined(QUASAR_HIP_GFX1150)
    // Strix Point (gfx1150, Radeon 890M / 880M, integrated): the same RDNA 3.5 paths (builds with gfx1150 only)
    if (p.integrated != 0 && quasar::kernels::gfx_arch_is(p.gcnArchName, "gfx1150")) return true;
#endif
    return quasar::kernels::gfx_arch_is_gfx1151(p.gcnArchName) && (p.multiProcessorCount == 20 || p.multiProcessorCount == 40) && p.integrated != 0;
}
#endif

/// The switch is on AND every visible device is a Strix Halo.  One line on stderr the first time it is asked when the switch is set
/// (taken, or refused and why); nothing at all when it is not set.
inline bool halo_q4_active() {
    static const bool on = [] {
        if (!halo_q4_requested()) return false;
#if defined(QUASAR_USE_HIP) && !defined(QUASAR_HIP_GFX906)
        int n = 0;
        if (cudaGetDeviceCount(&n) != cudaSuccess || n < 1) {
            (void) cudaGetLastError();
            std::fprintf(stderr, "quasar: QUASAR_HALO_Q4=1 refused: no HIP device; the engine runs without it\n");
            return false;
        }
        for (int d = 0; d < n && d < 64; ++d) {
            if (!halo_q4_card(d)) {
                cudaDeviceProp p{};
                const bool got = cudaGetDeviceProperties(&p, d) == cudaSuccess;
                if (!got) (void) cudaGetLastError();
                std::fprintf(stderr, "quasar: QUASAR_HALO_Q4=1 refused: device %d (%s, %d CUs, %s) is not a Strix Halo (gfx1151, 40 CUs, "
                                     "integrated); the engine runs without it\n",
                             d, got ? p.gcnArchName : "?", got ? p.multiProcessorCount : 0, got && p.integrated ? "integrated" : "discrete");
                return false;
            }
        }
        std::fprintf(stderr, "quasar: QUASAR_HALO_Q4=1: Strix Halo (gfx1151, 40 CUs, integrated) matched, %s mode (%s)\n",
                     halo_q4_env("QUASAR_HALO_Q4_EXACT") ? "exact" : "fast",
                     halo_q4_env("QUASAR_HALO_Q4_EXACT") ? "QUASAR_HALO_Q4_EXACT=1: greedy output identical to the switch off"
                                                         : "QUASAR_HALO_Q4_EXACT=1 keeps only the bitwise parts");
        return true;
#else
        std::fprintf(stderr, "quasar: QUASAR_HALO_Q4=1 refused: not a HIP (gfx1151) build; the engine runs without it\n");
        return false;
#endif
    }();
    return on;
}

/// QUASAR_HALO_Q4_EXACT=1 on a matched card: only the bitwise parts.
inline bool halo_q4_exact() {
    static const bool e = halo_q4_active() && halo_q4_env("QUASAR_HALO_Q4_EXACT");
    return e;
}

/// The fast (lossy) parts: the switch on, the card matched, QUASAR_HALO_Q4_EXACT unset.
inline bool halo_q4_fast() { return halo_q4_active() && !halo_q4_exact(); }

/// A sub-switch of the Strix Halo set (QUASAR_HALO_Q4_<NAME>=0 turns one part off; default on while the set is active).  Callers pass the
/// name as a string literal (tools/settings_register.py finds the reads by the `_env` in this function's name).
inline bool halo_q4_env_part(const char* name) {
    if (!halo_q4_active()) return false;
    const char* v = std::getenv(name);
    return !(v != nullptr && v[0] == '0');
}

}  // namespace quasar::core
