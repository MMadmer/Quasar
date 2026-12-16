// metal/src/engine/stubs_0145.cpp - the kernel-library entry points the 0.1.45 sources added and Metal does not implement yet.
// Same job and shape as stubs.cpp (each stops the engine with its name, metal/src/engine/missing.cpp). Written from the linker's
// undefined-symbol report because tools/gen_stubs.py reads an older clang AST dump format than macOS 27's clang prints.
// A symbol that gets a Metal implementation is deleted from here. fused_gr_persist_init / fused_gr_read_persist / f16_range_read /
// gemm_f16_range_read are opt-in features of the HIP and Turing builds: off on Metal, so they answer "nothing to do" instead of stopping the engine.

#include "quasar/kernels/bf16_bits.hpp"
#include "quasar/kernels/bf16_gemv.hpp"
#include "quasar/kernels/cvec.hpp"
#include "quasar/kernels/dequant_bf16.hpp"
#include "quasar/kernels/dequant_s2.hpp"
#include "quasar/kernels/elementwise.hpp"
#include "quasar/kernels/f16_bits.hpp"
#include "quasar/kernels/fused_gdn.hpp"
#include "quasar/kernels/fused_gr.hpp"
#include "quasar/kernels/gdn.hpp"
#include "quasar/kernels/gfx_arch.hpp"
#include "quasar/kernels/gr.hpp"
#include "quasar/kernels/iq_kernels.hpp"
#include "quasar/kernels/kv_q4.hpp"
#include "quasar/kernels/kv_q8.hpp"
#include "quasar/kernels/kv_stream.hpp"
#include "quasar/kernels/mrope.hpp"
#include "quasar/kernels/native_flash_attn.hpp"
#include "quasar/kernels/native_gdn.hpp"
#include "quasar/kernels/native_gdn_preprocess.hpp"
#include "quasar/kernels/native_gr_norm.hpp"
#include "quasar/kernels/native_gr_postops.hpp"
#include "quasar/kernels/native_mmvq.hpp"
#include "quasar/kernels/native_moe.hpp"
#include "quasar/kernels/native_ple_postops.hpp"
#include "quasar/kernels/native_qsa.hpp"
#include "quasar/kernels/native_qsa_indexer.hpp"
#include "quasar/kernels/native_qsa_score.hpp"
#include "quasar/kernels/native_rope.hpp"
#include "quasar/kernels/native_router.hpp"
#include "quasar/kernels/ngram.hpp"
#include "quasar/kernels/pdl.hpp"
#include "quasar/kernels/ple.hpp"
#include "quasar/kernels/qsa.hpp"
#include "quasar/kernels/qsa_decode_attn.hpp"
#include "quasar/kernels/qsa_prompt_attn.hpp"
#include "quasar/kernels/qsa_select.hpp"
#include "quasar/kernels/quantize_act.hpp"
#include "quasar/kernels/rope.hpp"
#include "quasar/kernels/rope_scaling.hpp"
#include "quasar/kernels/route_prior.hpp"
#include "quasar/kernels/router_top10.hpp"
#include "quasar/kernels/s2_expert_grouped.hpp"
#include "quasar/kernels/s2_gemv.hpp"
#include "quasar/kernels/s2_gemv_q8.hpp"
#include "quasar/kernels/s_gemv.hpp"
#include "quasar/kernels/sampler.hpp"
#include "quasar/kernels/shared_expert.hpp"
#include "quasar/kernels/verify_kernels.hpp"
#include "quasar/kernels/cpu/expert.hpp"
#include "quasar/kernels/cpu/expert_layout.hpp"
#include "quasar/kernels/cpu/iq_avx1.hpp"
#include "quasar/kernels/cpu/iq_avx2.hpp"
#include "quasar/kernels/cpu/iq_avx512.hpp"
#include "quasar/kernels/cpu/kq_avx1.hpp"
#include "quasar/kernels/cpu/kq_avx2.hpp"
#include "quasar/kernels/cpu/native_expert.hpp"
#include "quasar/kernels/cpu/pool.hpp"
#include "quasar/prefill/gemm.hpp"
#include "quasar/prefill/kernels.hpp"
#include "quasar/prefill/moe_fused.hpp"
#include "quasar/prefill/moe_fused_iq.hpp"
#include "quasar/prefill/moe_mmq.hpp"
#include "quasar/prefill/prefill.hpp"
#include "quasar/prefill/share_rules.hpp"
#include "quasar/prefill/xmx_moe.hpp"
#include "quasar/core/arch_defaults.hpp"
#include "quasar/core/batch_rows.hpp"
#include "quasar/core/conversation_buffer.hpp"
#include "quasar/core/conversation_cache.hpp"
#include "quasar/core/conversation_file.hpp"
#include "quasar/core/conversation_memory.hpp"
#include "quasar/core/conversation_snapshot.hpp"
#include "quasar/core/coupled_draft.hpp"
#include "quasar/core/device.hpp"
#include "quasar/core/dma_batch.hpp"
#include "quasar/core/emulate.hpp"
#include "quasar/core/exchange_storage.hpp"
#include "quasar/core/expert_cache.hpp"
#include "quasar/core/expert_source.hpp"
#include "quasar/core/foresight_swap.hpp"
#include "quasar/core/graph.hpp"
#include "quasar/core/hit_hook.hpp"
#include "quasar/core/layer.hpp"
#include "quasar/core/layout.hpp"
#include "quasar/core/logit_bias.hpp"
#include "quasar/core/mtp.hpp"
#include "quasar/core/native_dense.hpp"
#include "quasar/core/native_head.hpp"
#include "quasar/core/on_device.hpp"
#include "quasar/core/peer_experts.hpp"
#include "quasar/core/pinned.hpp"
#include "quasar/core/pinned_ring.hpp"
#include "quasar/core/progress.hpp"
#include "quasar/core/remote_expert_opt.hpp"
#include "quasar/core/remote_experts.hpp"
#include "quasar/core/session.hpp"
#include "quasar/core/session_save_reclaim.hpp"
#include "quasar/core/spec_prob.hpp"
#include "quasar/core/verify.hpp"
#include "quasar/core/vmm.hpp"
#include "quasar/core/weights.hpp"
#include "quasar/platform/aux_cpus.hpp"
#include "quasar/platform/direct_file.hpp"
#include "quasar/platform/host_limits.hpp"
#include "quasar/platform/memory.hpp"
#include "quasar/ngram/ple_reader.hpp"
#include "quasar/spec/controller.hpp"
#include "quasar/spec/draft_policy.hpp"
#include "quasar/spec/draft_source.hpp"
#include "quasar/spec/suffix_drafter.hpp"
#include <type_traits>

#include <type_traits>

namespace quasar::metal_engine { void missing(const char* name); }

namespace quasar::kernels { void copy_rows_from_mapped_after(unsigned int const* p0, unsigned int p1, float* p2, float const* p3, long long p4, long long p5, int const* p6, int const* p7, void* p8) { quasar::metal_engine::missing("quasar::kernels::copy_rows_from_mapped_after"); } }
namespace quasar::kernels::cpu { void iq256_gu_rows_exact_one(int p0, unsigned char const* p1, unsigned long p2, unsigned long p3, int p4, void const* p5, float* p6, int p7, int p8) { quasar::metal_engine::missing("quasar::kernels::cpu::iq256_gu_rows_exact_one"); } }
namespace quasar::kernels { void fused_gr_persist_init() {  } }
namespace quasar::kernels { bool fused_gr_read_persist(quasar::kernels::FusedGrArgs const* p0, int p1, void* p2) {  return false; } }
namespace quasar::kernels { void gdn_step_norm_groups(quasar::kernels::GdnGroups const& p0, float const* p1, int p2, float const* p3, float const* p4, float const* p5, float const* p6, float p7, float* p8, int p9, int p10, bool p11, void* p12, bool p13) { quasar::metal_engine::missing("quasar::kernels::gdn_step_norm_groups"); } }
namespace quasar::kernels { void handoff_publish(float* p0, float const* p1, long long p2, float const* p3, long long p4, float const* p5, long long p6, unsigned int* p7, unsigned int* p8, void* p9, unsigned int const* p10) { quasar::metal_engine::missing("quasar::kernels::handoff_publish"); } }
namespace quasar::kernels { void hc_q8_to_bf16(void const* p0, float const* p1, unsigned short* p2, long long p3, void* p4) { quasar::metal_engine::missing("quasar::kernels::hc_q8_to_bf16"); } }
namespace quasar::kernels { void native_quantize_q8_1_il(float const* p0, void* p1, void* p2, int p3, int p4, void* p5) { quasar::metal_engine::missing("quasar::kernels::native_quantize_q8_1_il"); } }
namespace quasar::kernels { void qsa_block_scores_rows(quasar::kernels::QsaScoreRows const& p0, float const* p1, int const* p2, long long p3, long long p4, quasar::kernels::QsaShapes const& p5, float* p6, void* p7) { quasar::metal_engine::missing("quasar::kernels::qsa_block_scores_rows"); } }
namespace quasar::kernels { void qsa_decode_attn_batch_rows(float const* p0, quasar::kernels::QsaAttnPoolsRows const& p1, int const* p2, int const* p3, long long p4, quasar::kernels::QsaShapes const& p5, float* p6, float* p7, long long p8, void* p9) { quasar::metal_engine::missing("quasar::kernels::qsa_decode_attn_batch_rows"); } }
namespace quasar::kernels { bool qsa_decode_attn_split(float const* p0, quasar::kernels::QsaAttnPools const& p1, int const* p2, int const* p3, long long p4, quasar::kernels::QsaShapes const& p5, float* p6, unsigned long long p7, float* p8, long long p9, void* p10) { quasar::metal_engine::missing("quasar::kernels::qsa_decode_attn_split"); return {}; } }
namespace quasar::kernels { bool qsa_decode_attn_split_gated_q8(float const* p0, quasar::kernels::QsaAttnPools const& p1, int const* p2, int const* p3, long long p4, quasar::kernels::QsaShapes const& p5, float* p6, unsigned long long p7, float const* p8, void* p9, long long p10, void* p11) { quasar::metal_engine::missing("quasar::kernels::qsa_decode_attn_split_gated_q8"); return {}; } }
namespace quasar::kernels { void res_patch(int* p0, int const* p1, int p2, void* p3) { quasar::metal_engine::missing("quasar::kernels::res_patch"); } }
namespace quasar::kernels { void wait_copy_i32_from_mapped(unsigned int const* p0, unsigned int p1, int* p2, int const* p3, long long p4, void* p5) { quasar::metal_engine::missing("quasar::kernels::wait_copy_i32_from_mapped"); } }
namespace quasar::kernels { void wait_flag_ge_stamped(unsigned int const* p0, unsigned int p1, unsigned long long* p2, unsigned long long* p3, void* p4) { quasar::metal_engine::missing("quasar::kernels::wait_flag_ge_stamped"); } }
namespace quasar::kernels { void wait_handoff(unsigned int const* p0, unsigned int p1, unsigned int* p2, unsigned long long p3, void* p4) { quasar::metal_engine::missing("quasar::kernels::wait_handoff"); } }
namespace quasar::prefill { void moe_scatter_add(float const* p0, int const* p1, int const* p2, int const* p3, float const* p4, long long p5, float* p6, void* p7) { quasar::metal_engine::missing("quasar::prefill::moe_scatter_add"); } }
namespace quasar::prefill { void moe_shared_init(float const* p0, float const* p1, float* p2, long long p3, void* p4) { quasar::metal_engine::missing("quasar::prefill::moe_shared_init"); } }
namespace quasar::prefill { bool f16_range_read(float& p0, unsigned long long& p1, bool p2) {  return false; } }
namespace quasar::prefill { bool gemm_f16_range_read(float* p0, unsigned long long* p1, bool p2) {  return false; } }
namespace quasar::prefill { void gr_norm(float const* p0, float const* p1, float p2, float* p3, unsigned short* p4, long long p5, void* p6, unsigned short* p7, bool p8) { quasar::metal_engine::missing("quasar::prefill::gr_norm"); } }
namespace quasar::prefill { void gr_norm_rs(float const* p0, float const* p1, float p2, float* p3, unsigned short* p4, long long p5, void* p6, unsigned short* p7, long long p8, bool p9) { quasar::metal_engine::missing("quasar::prefill::gr_norm_rs"); } }
namespace quasar::prefill { void gr_write_cvec_norm_rs(float* p0, float const* p1, float const* p2, long long p3, float const* p4, float const* p5, int const* p6, int p7, float const* p8, float p9, float* p10, unsigned short* p11, long long p12, void* p13, unsigned short* p14, long long p15, bool p16) { quasar::metal_engine::missing("quasar::prefill::gr_write_cvec_norm_rs"); } }
namespace quasar::prefill { void gr_write_norm_rs(float* p0, float const* p1, float const* p2, long long p3, float const* p4, float p5, float* p6, unsigned short* p7, long long p8, void* p9, unsigned short* p10, long long p11, bool p12) { quasar::metal_engine::missing("quasar::prefill::gr_write_norm_rs"); } }
// pf_wmma (QUASAR_PF_WMMA=1, Volta prompt experts) is CUDA only; the prefill code of 148/149 references it, so the Metal link needs the entry point. Off on Metal: "not launched".
namespace quasar::kernels { bool gemm_iq_f16_grouped(int p0, void const* p1, unsigned long p2, int p3, int p4, void const* p5, int p6, int const* p7, int p8, int p9, float* p10, int p11, void* p12) { return false; } }
// QUASAR_Q8_SM60 (Pascal GP100, opt-in): a no-op on Metal; NativeHead::load()/unload() call these for a Q8_0 head, so they must exist and answer "nothing packed".
namespace quasar::kernels { bool native_q8_0_sm60_pack(void const* p0, int p1, int p2, char const* p3) { return false; } }
namespace quasar::kernels { void native_q8_0_sm60_release(void const* p0) { } }
// the MTP drafter's QUASAR_MTP_Q8_SM60 packing (mtp.cpp): nothing packed on Metal
namespace quasar::kernels { bool native_q8_0_sm60_pack_quiet(void const* p0, int p1, int p2, char const* p3) { return false; } }
namespace quasar::kernels { bool native_q8_0_sm60_pack_in_place(void* p0, int p1, int p2, char const* p3) { return false; } }
namespace quasar::kernels { bool native_q8_0_inplace_enabled() { return false; } }
namespace quasar::kernels { bool native_q8_0_inplace_eligible(int, int) { return false; } }
namespace quasar::kernels { bool native_q8_0_packed_lookup(const void*, const int8_t*&, const void*&) { return false; } }
// QUASAR_SELECT_LONG (verify.cpp's long-context decode select): CUDA only; never reached on Metal (no scratch asked for)
namespace quasar::kernels { long long qsa_topk_multi_scratch_ints(long long p0) { return 0; } }
namespace quasar::kernels { void qsa_block_topk_long(float const* p0, int const* p1, long long p2, long long p3, long long p4, quasar::kernels::QsaShapes const& p5, int* p6, void* p7, long long p8, int* p9) { quasar::metal_engine::missing("quasar::kernels::qsa_block_topk_long"); } }
namespace quasar::kernels { void qsa_block_scores_long(float const* p0, float const* p1, float const* p2, int const* p3, long long p4, long long p5, quasar::kernels::QsaShapes const& p6, float* p7, void* p8, long long p9) { quasar::metal_engine::missing("quasar::kernels::qsa_block_scores_long"); } }
// only reached with pf_wmma (off on Metal)
namespace quasar::prefill { void swiglu_split_f16(float const* p0, unsigned short* p1, long long p2, int p3, bool p4, void* p5) { } }
// QUASAR_PLE_COMPACT (opt-in, CUDA / HIP prompt path): prefill.cpp references it; the Metal prompt runs through its window and never reaches it.
namespace quasar::kernels { void ple_iq4nl_dequant(const uint8_t* p0, int64_t p1, float* p2, void* p3) { quasar::metal_engine::missing("quasar::kernels::ple_iq4nl_dequant"); } }
namespace quasar::kernels { void ple_q8_0_dequant(const uint8_t* p0, int64_t p1, float* p2, void* p3) { quasar::metal_engine::missing("quasar::kernels::ple_q8_0_dequant"); } }
namespace quasar::kernels { void ple_bf16_dequant(const uint8_t* p0, int64_t p1, float* p2, void* p3) { quasar::metal_engine::missing("quasar::kernels::ple_bf16_dequant"); } }
// QUASAR_DEQUANT_SIDE (opt-in, CUDA only): off on Metal; the prompt path takes no second scratch and set_dequant_side(nullptr) keeps the serial form.
namespace quasar::prefill { bool gemm_dequant_side() { return false; } }
auto quasar::prefill::Gemm::set_dequant_side(uint16_t* p0, std::string& p1) -> bool { if (p0 == nullptr) return true; quasar::metal_engine::missing("quasar::prefill::Gemm::set_dequant_side"); return false; }
namespace quasar::kernels { void argmax_rows_val_idx(const float* p0, int p1, int p2, int p3, void* p4, float* p5, int32_t* p6, void* p7) { quasar::metal_engine::missing("quasar::kernels::argmax_rows_val_idx"); } }
namespace quasar::kernels { void argmax_merge_halves(const float* p0, const int32_t* p1, const float* p2, const int32_t* p3, int p4, int32_t* p5, void* p6) { quasar::metal_engine::missing("quasar::kernels::argmax_merge_halves"); } }
namespace quasar::kernels { void or_u32_rows(uint32_t* p0, const uint32_t* p1, int p2, void* p3) { quasar::metal_engine::missing("quasar::kernels::or_u32_rows"); } }
