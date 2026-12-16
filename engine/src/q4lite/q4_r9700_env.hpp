// Copyright (c) 2026 Niko1221 and the Quasar contributors
// SPDX-License-Identifier: MIT
//
// src/q4lite/q4_r9700_env.hpp - quasar-q4-lite's QUASAR_R9700_Q4 request (pure, no GPU headers, so it is unit-tested).
// quasar-q4-lite keeps the switch OFF unless it is set: unset -> off, QUASAR_R9700_Q4=1 -> fast, + QUASAR_R9700_Q4_EXACT=1 ->
// exact, QUASAR_R9700_Q4_EXACT=1 alone -> exact. (The main `quasar` engine defaults to exact on a validated R9700 instead:
// quasar/core/r9700_q4.hpp. On quasar-q4-lite EXACT measured 4-8% slower than stock on the R9700, so no default here.)
#pragma once

namespace quasar::q4lite::r9700 {

inline bool env_truthy(const char* v) {
    if (!v || !v[0]) return false;
    return v[0] != '0' && v[0] != 'f' && v[0] != 'F' && v[0] != 'n' && v[0] != 'N';
}

// -1 = off, 1 = exact, 2 = fast
inline int resolve_mode(const char* q, const char* ex) {
    const bool req = env_truthy(q);
    const bool exact = env_truthy(ex);
    if (!req && !exact) return -1;
    return exact ? 1 : 2;
}

}  // namespace quasar::q4lite::r9700
