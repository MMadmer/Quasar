#!/bin/bash
# Build both engines of the f-0226-q4-kv checkout on boston (CPU only, nice): the GGUF path `quasar` (q4_lite geometry) and quasar-q4-lite.
# usage: kv_build2.sh <srcdir> <outdir> [jobs]      -> <outdir>/gguf/quasar, <outdir>/q4lite/quasar-q4-lite
set -u
SRC=$1; OUT=$2; J=${3:-16}
export PATH=/usr/local/cuda-13.1/bin:$PATH
cd "$SRC" || exit 1
date
git log --oneline -1
cmake -G Ninja -S engine -B "$OUT/gguf" -DCMAKE_BUILD_TYPE=Release -DQUASAR_ENABLE_CUDA=ON -DQUASAR_BUILD_TESTS=OFF \
  -DQUASAR_NATIVE_EXPERTS=ON -DQUASAR_PORTABLE=ON -DQUASAR_Q6K_EXPERTS=ON \
  "-DCMAKE_CUDA_ARCHITECTURES=86-real;86-virtual" -DQUASAR_GEOMETRY=q4_lite > "$OUT/gguf.cfg.log" 2>&1 || { tail -20 "$OUT/gguf.cfg.log"; exit 1; }
nice -n 10 cmake --build "$OUT/gguf" --target quasar -j "$J" 2>&1 | tail -25
date
ls -la "$OUT/gguf/quasar"
cmake -S engine/src/q4lite -B "$OUT/q4lite" -G Ninja -DQ4LITE_CUDA_ARCH=86 -DCMAKE_CUDA_COMPILER=/usr/local/cuda-13.1/bin/nvcc -DCMAKE_BUILD_TYPE=Release > "$OUT/q4lite.cfg.log" 2>&1 || { tail -20 "$OUT/q4lite.cfg.log"; exit 1; }
nice -n 10 cmake --build "$OUT/q4lite" -j "$J" 2>&1 | tail -25
date
ls -la "$OUT/q4lite/quasar-q4-lite"
sha256sum "$OUT/gguf/quasar" "$OUT/q4lite/quasar-q4-lite"
