#pragma once
#include <sycl/sycl.hpp>
namespace quasar::core { struct SessionState; }
namespace quasar::prefill {
void configure_bmg_window(core::SessionState& ss, sycl::queue& queue, bool single_unbatched);
}
