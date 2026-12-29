#!/bin/sh
# Builds the HIP probe kernels into the in-package archive the Blood build links
# against. Same shape as engine/kernels/build.sh, without the FITQ occupancy gate.
#
#   sh probes/hip/build.sh
#
# Outputs:
#   probes/hip/build/probe.o
#   probes/hip/vendor/lib/libprobe_kernels.a
#   probes/hip/vendor/lib/libamdhip64.so   (linker script: lib_dirs must stay in-package)
set -eu

here=$(cd "$(dirname "$0")" && pwd)
rocm=${ROCM_PATH:-/opt/rocm}

mkdir -p "$here/build" "$here/vendor/lib"

"$rocm/bin/hipcc" -O3 -std=c++17 --offload-arch=gfx1201 -fPIC \
    -c "$here/kernels/probe.cpp" -o "$here/build/probe.o"

rm -f "$here/vendor/lib/libprobe_kernels.a"
ar rcs "$here/vendor/lib/libprobe_kernels.a" "$here/build/probe.o"

printf 'INPUT(%s/lib/libamdhip64.so.7)\n' "$rocm" > "$here/vendor/lib/libamdhip64.so"

echo "built $here/vendor/lib/libprobe_kernels.a"
