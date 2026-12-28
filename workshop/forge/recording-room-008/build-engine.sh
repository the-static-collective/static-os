#!/bin/sh
set -eu
test "$#" = 1 || { echo 'Usage: sh build-engine.sh NEW-DIRECTORY'; exit 2; }
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
d=$1;test ! -e "$d";mkdir "$d";d=$(cd "$d" && pwd)
git init "$d/engine";git -C "$d/engine" remote add origin https://github.com/ServeurpersoCom/acestep.cpp.git
git -C "$d/engine" fetch --depth 1 origin dea01b490beb0a58dfd6d4b8d37bfb8392236176
git -C "$d/engine" checkout --detach FETCH_HEAD
test "$(git -C "$d/engine" rev-parse HEAD)" = dea01b490beb0a58dfd6d4b8d37bfb8392236176
git -C "$d/engine" submodule update --init --recursive --depth 1
test "$(git -C "$d/engine/ggml" rev-parse HEAD)" = 9b044a1dabb929ba14444fab3fdff5ddebe067ee
cmake -S "$d/engine" -B "$d/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_PROJECT_INCLUDE="$here/limited-build.cmake" -DBUILD_SHARED_LIBS=OFF -DGGML_BACKEND_DL=OFF -DGGML_NATIVE=OFF -DGGML_AVX=ON -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON -DGGML_AVX512=OFF -DGGML_BLAS=OFF -DGGML_RPC=OFF -DGGML_CUDA=OFF -DGGML_METAL=OFF -DGGML_VULKAN=OFF -DGGML_SYCL=OFF -DGGML_OPENCL=OFF -DGGML_HIP=OFF
cmake --build "$d/build" --target ace-lm ace-synth --parallel 4
sha256sum "$d/build/ace-lm" "$d/build/ace-synth"
echo 'A rebuilt binary is a new candidate unless its digest exactly matches the independently checked lock.'
