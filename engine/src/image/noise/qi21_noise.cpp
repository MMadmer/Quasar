// src/image/noise/qi21_noise.cpp - see include/quasar/image/qi21_noise.hpp.
#include "quasar/image/qi21_noise.hpp"

#include "quasar_noise.hpp"   // tools/image/sdcpp_noise (one source for sd-cli's patch and for this)

namespace quasar::image {

std::vector<float> qi21_noise(uint64_t seed, uint32_t n) { return quasar_noise::randn(seed, n, 0); }

}  // namespace quasar::image
