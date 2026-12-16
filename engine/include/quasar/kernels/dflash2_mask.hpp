// Visibility of a key in the speculative block (context masking is separate).
#pragma once

#if defined(__CUDACC__) || defined(__HIPCC__)
#define QUASAR_DF2_MASK_HD __host__ __device__
#else
#define QUASAR_DF2_MASK_HD
#endif
namespace quasar::kernels {
QUASAR_DF2_MASK_HD constexpr bool df2_block_key_visible(bool causal, int query_row, int key_row) {
    return !causal || key_row <= query_row;
}
}  // namespace quasar::kernels
#undef QUASAR_DF2_MASK_HD
