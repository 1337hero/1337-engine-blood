#!/usr/bin/env python3
"""gfx1201 occupancy gate for the FITQ kernels.

Mirrors the Rust reference's build.rs: compile kernels/fitq.cpp with
`--save-temps`, read the `.num_vgpr` / `.numbered_sgpr` / `.private_seg_size`
metadata the compiler writes into the device assembly, and fail when a hot
kernel spills to scratch or needs more VGPRs than its occupancy budget allows.

    python3 engine/kernels/isa_gate.py [--report] [isa-dir]

Exit status is non-zero when the gate fails.
"""

import os
import pathlib
import re
import subprocess
import sys
import tempfile

HOT_KERNELS = [
    ("moe_down_grouped", "k_fitq_moe_grouped_k256", 96),
    ("moe_down_pairs", "k_fitq_moe_pairs_k256", 96),
    ("moe_gu_grouped", "k_fitq_moe_groupedILi4", 96),
    ("moe_gu_swiglu", "k_fitq_moe_grouped_gu_swiglu", 96),
    ("moe_back_half", "k_fitq_moe_back_half", 128),
    ("moe_gu_pairs", "k_fitq_moe_pairsILi", 96),
    ("plain8_tiled", "k_fitq_plain8_tiledILi8", 96),
    ("plain8_tiled_m64", "k_fitq_plain8_tiled_m64", 96),
    ("hc_du_combine", "k_fitq_hc_du_combineILi", 96),
]

KERNELS_DIR = pathlib.Path(__file__).resolve().parent


def waves_per_simd_gfx1201(vgpr: int) -> int:
    granule = (vgpr + 23) // 24 * 24
    if granule == 0:
        return 16
    return min(16, 1536 // granule)


def compile_isa(isa_dir: pathlib.Path) -> None:
    rocm = os.environ.get("ROCM_PATH", "/opt/rocm")
    obj = isa_dir / "fitq_gate.o"
    subprocess.run(
        [f"{rocm}/bin/hipcc", "-O3", "-std=c++17", "--offload-arch=gfx1201", "-fPIC",
         "--save-temps", "-c", str(KERNELS_DIR / "fitq.cpp"), "-o", str(obj)],
        cwd=isa_dir,
        check=True,
    )


def device_asm(isa_dir: pathlib.Path) -> pathlib.Path:
    for path in sorted(isa_dir.iterdir()):
        if path.suffix == ".s" and ".num_vgpr," in path.read_text(errors="ignore"):
            return path
    raise SystemExit("hipcc --save-temps produced no device .s file with .num_vgpr metadata")


def parse_isa(text: str):
    kernels = {}
    for line in text.splitlines():
        trimmed = line.strip()
        if not trimmed.startswith(".set .L"):
            continue
        rest = trimmed[len(".set .L"):]
        if "," not in rest:
            continue
        lhs, rhs = rest.split(",", 1)
        try:
            value = int(rhs.strip())
        except ValueError:
            continue
        for suffix, field in ((".num_vgpr", "vgpr"), (".numbered_sgpr", "sgpr"),
                              (".private_seg_size", "scratch")):
            if lhs.endswith(suffix):
                sym = lhs[: -len(suffix)]
                kernels.setdefault(sym, {"vgpr": 0, "sgpr": 0, "scratch": 0})[field] = value
    return kernels


def main() -> int:
    args = sys.argv[1:]
    report = "--report" in args
    args = [a for a in args if a != "--report"]
    if args:
        isa_dir = pathlib.Path(args[0])
    else:
        isa_dir = pathlib.Path(tempfile.mkdtemp(prefix="fitq-isa-"))
        compile_isa(isa_dir)
    kernels = parse_isa(device_asm(isa_dir).read_text(errors="ignore"))

    failures = []
    for label, pattern, max_vgpr in HOT_KERNELS:
        found = {sym: isa for sym, isa in kernels.items() if pattern in sym}
        if not found:
            failures.append(f"ISA gate: hot kernel {label} ({pattern}) not found")
            continue
        for sym, isa in found.items():
            waves = waves_per_simd_gfx1201(isa["vgpr"])
            if report:
                print(f"ISA {label}: vgpr={isa['vgpr']} sgpr={isa['sgpr']} "
                      f"scratch={isa['scratch']} waves={waves}/16 ({sym})")
            if isa["scratch"] > 0:
                failures.append(f"{label} ({sym}): scratch spill {isa['scratch']} B (expected 0)")
            if isa["vgpr"] > max_vgpr:
                failures.append(
                    f"{label} ({sym}): {isa['vgpr']} VGPR > {max_vgpr} ({waves}/16 waves/SIMD)")

    if failures:
        print("gfx1201 ISA occupancy gate failed:\n  " + "\n  ".join(failures), file=sys.stderr)
        return 1
    print(f"isa gate ok: {len(HOT_KERNELS)} hot kernels within gfx1201 occupancy")
    return 0


if __name__ == "__main__":
    sys.exit(main())
