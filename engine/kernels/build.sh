#!/bin/sh
# Builds the RDNA4 FITQ kernels into the in-package archive the Blood build links
# against. Mirrors the Rust reference's build.rs (hipcc, static archive, amdhip64).
#
#   sh engine/kernels/build.sh
#
# Outputs:
#   engine/build/fitq.o
#   engine/vendor/lib/libfitq_kernels.a
#   engine/vendor/lib/libamdhip64.so   (linker script: lib_dirs must stay in-package)
set -eu

here=$(cd "$(dirname "$0")/.." && pwd)
rocm=${ROCM_PATH:-/opt/rocm}

mkdir -p "$here/build" "$here/vendor/lib"

if [ "${FITQ_SKIP_ISA_GATE:-0}" != "1" ]; then
    python3 "$here/kernels/isa_gate.py" || exit 1
fi

"$rocm/bin/hipcc" -O3 -std=c++17 --offload-arch=gfx1201 -fPIC \
    -c "$here/kernels/fitq.cpp" -o "$here/build/fitq.o"

rm -f "$here/vendor/lib/libfitq_kernels.a"
ar rcs "$here/vendor/lib/libfitq_kernels.a" "$here/build/fitq.o"

printf 'INPUT(%s/lib/libamdhip64.so.7)\n' "$rocm" > "$here/vendor/lib/libamdhip64.so"

echo "built $here/vendor/lib/libfitq_kernels.a"
