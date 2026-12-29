# blood-hip-probe

Make-or-break probe: can Blood drive HIP on a R9700 as 1337-engine's host does?

## Layout

- `kernels/probe.cpp` — HIP kernels + C ABI (`extern "C"`), built by hipcc into `vendor/lib/libprobe_kernels.a`
- `vendor/lib/libamdhip64.so` — linker script (`INPUT(/opt/rocm/lib/libamdhip64.so.7)`), since `lib_dirs` must stay in-package
- `probe.blood` — `extern service HipRt` (direct `libamdhip64` calls) + `extern service Kernels` (the hipcc archive), `main`
- `handle_probe.blood` — the `fitq.cpp` call shape: raw device pointers, stream handle, `mut err` out-param
- `probe_tests.blood` — `blood test` over real GPU execution

## Build

```sh
/opt/rocm/bin/hipcc -O3 -std=c++17 --offload-arch=gfx1201 -fPIC -c kernels/probe.cpp -o build/probe.o
ar rcs vendor/lib/libprobe_kernels.a build/probe.o
blood check && blood test && blood build && ./hip_probe
```

## Findings (0.0.25, R9700 x3, ROCm 7.17)

- `extern service` binds straight to `libamdhip64`: `hipGetDeviceCount` -> 3, `hipDeviceGetName` -> AMD Radeon AI PRO R9700
- The hipcc static archive links as-is: `libs: ["probe_kernels", "amdhip64"]`
- `@ptr x: [f32]` gives a flat pointer, `std.ffi.Ptr<T>` / `MutPtr<T>` carry device pointers, `mut err: i32` is an `int*` out-param
- `blood test` executes GPU kernels (3 tests, ~0.5 s), `provide { Kernels }` for extern services, `provide { std.Unsafe }` for `from_raw`
- Launch cost from Blood: 11.2 us/launch, C++ baseline 11.1 us — no measurable FFI overhead
- Friction: `lib_dirs` / `libs` / `ld_flags` refuse any path outside the package (so no `/opt/rocm/lib`); capability needs cascade up to main/test
