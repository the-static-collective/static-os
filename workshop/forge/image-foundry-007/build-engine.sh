#!/bin/sh
# Fresh source checkout only; no model fetch, installation or automatic execution.
set -eu
test "$#" = 1 || { echo 'Usage: build-engine.sh NEW-DIRECTORY'; exit 2; }
here="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
d="$1";test ! -e "$d";mkdir -p "$d";d="$(cd "$d" && pwd)"
git init "$d/engine";git -C "$d/engine" remote add origin https://github.com/leejet/stable-diffusion.cpp.git
git -C "$d/engine" fetch --depth 1 origin 400a53052b71177602590abfb33f8a39829d7d0a
git -C "$d/engine" checkout --detach FETCH_HEAD
test "$(git -C "$d/engine" rev-parse HEAD)" = 400a53052b71177602590abfb33f8a39829d7d0a
git -C "$d/engine" submodule update --init --recursive --depth 1 ggml
test "$(git -C "$d/engine/ggml" rev-parse HEAD)" = 1b15aef807daf06dd5b1818970f53a1f1855fc73
git -C "$d/engine" submodule status --recursive >"$d/submodules.txt"
cmake -S "$d/engine" -B "$d/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_PROJECT_INCLUDE="$here/limited-build.cmake" -DSD_CUDA=OFF -DSD_HIPBLAS=OFF -DSD_METAL=OFF -DSD_VULKAN=OFF -DSD_OPENCL=OFF -DSD_SYCL=OFF -DSD_MUSA=OFF -DSD_OPENSSL=OFF -DSD_SERVER_BUILD_FRONTEND=OFF -DSD_WEBP=OFF -DSD_WEBM=OFF -DSD_OPUS=OFF -DSD_BUILD_PCH=ON -DSD_BUILD_SHARED_LIBS=OFF -DSD_BUILD_SHARED_GGML_LIB=OFF -DSD_USE_SYSTEM_GGML=OFF -DGGML_NATIVE=OFF -DGGML_CPU=ON -DGGML_AVX=ON -DGGML_AVX2=ON -DGGML_F16C=ON -DGGML_FMA=ON -DGGML_AVX512=OFF -DGGML_RPC=OFF -DGGML_BACKEND_DL=OFF
cmake --build "$d/build" --target sd-cli --parallel 5
sha256sum "$d/build/bin/sd-cli";file "$d/build/bin/sd-cli";ldd "$d/build/bin/sd-cli"
echo 'A new build is a candidate: compare exact digest before admission. Different toolchain output requires independent re-review.'
