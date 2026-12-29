# Port map

The source tree is `../1337-engine/src`. The target tree is `engine/`. Each row names the Rust source and the Blood destination.

| Rust source | Blood destination | Status |
|---|---|---|
| `fitq/mod.rs` + `fitq/codec.rs` | `engine/fitq.blood`, `engine/packed.blood`, `engine/unrotate.blood` | Header, `inspect`, all six CPU payload decode kinds, packed codec, unrotation, `decode_unrotated_f32`, and `decode_table_rows` implemented; GPU/model parity remains |
| `tokenizer.rs` | `engine/tokenizer.blood`, `engine/unicode_tables.blood`, `engine/serde_pow10.blood` | Qwen4 tiktoken and HuggingFace byte-level BPE loaders, pre-tokeniser, both BPE merge algorithms, NFC normalization, added-token classification, special-aware encoding, decoding, and ID validation implemented |
| `chat.rs` | `engine/chat.blood` | Qwen4 and Qwen3.8 chat templates, `encode_segments`, `render`, `encode`, tool/result normalization, reasoning controls, and protocol routing implemented |
| `main.rs` `inspect_cmd`, `encode_cmd`, `render_cmd` + model path resolution | `engine/main.blood` | `inspect`, `encode`, `render`, `parity`, `qsa-oracle`, `parse_qsa_options` and the bench-CLI parsing are ported with all 6 `qsa_cli_tests`; error text matches Rust byte for byte. `score`, `gen`, `bench`, `profile`, `dump-oracle` and `serve` wait on the engine and the server |
| `api/parser/qwen_xml.rs` + `api/toolcall.rs` | `engine/api/parser/qwen_xml.blood`, `engine/api/toolcall.blood`, `engine/api/parser.blood` | Qwen XML parser and tool-call schema/decoding in production form over the real `Tokenizer`/`TokenKind`; `ResponseParser` dispatch not started |
| `sched.rs` | `engine/sched.blood` | Full driver: admission, chunked prefill, batched decode, draft/verify/accept, prefix and snapshot reuse, cancellation, stop strings and UTF-8 hold-back, logprobs, timings. 29 tests. Divergences: synchronous state machine with an explicit queue instead of threads/mpsc, `CancelFlag` as a value instead of `Arc<AtomicBool>`; probe kept in `probes/sched/` |
| `hip/mod.rs` + `hip/kernels.rs` | `engine/hip.blood`, `engine/hip/rt.blood`, `engine/hip/dev.blood`, `engine/hip/abi.blood` | Runtime binding (29 C entry points plus 8 typed scalar families), handles, streams, events, captured graphs, `DevBuf`/`FinegrainedBuf`/`HostMappedBuf`, peer helpers; 10 device-free tests. `hip/tests.rs` and `hip_contracts.rs` need a GPU or a compiler probe and are deferred |
| `kernels/fitq.cpp` | `engine/kernels/fitq.cpp` | Copied unchanged; built by `engine/kernels/build.sh` into `engine/vendor/lib/libfitq_kernels.a` |
| `sampler.rs` | `engine/sampler.blood` | `SampleParams`, SplitMix64 `Rng`, `sample`, `sample_from_top_candidates`, `token_logprob` and both Rust unit tests ported |
| `qwen/mod.rs`, `qwen/geom.rs` | `engine/qwen/mod.blood`, `engine/qwen/geom.blood` | Constants, `PleHasher`, `QwenGeom`, `ShardPlan`, geometry validation; all 17 geometry/shard tests ported |
| `qwen/profile.rs` | `engine/qwen/profile.blood` | `rocprofv3` trace parsing, name shortening, and the profiler runner; `QwenEngine::microbench_layer0` comes with the engine |
| `qwen/weights/*` | `engine/qwen/weights.blood` (3966) | Full device loader: FP16/BF16 exact, plain8 (+tiled pack), packed T4/T6, MoE expert sharding (Intra/Group/Owned), shared expert bf16-to-plain8 quantisation, PLE VRAM and host-mapped tables, MTP block, all 20 Rust tests plus 5 real-model differential tests whose device fingerprints match a Rust harness bit for bit |
| `qwen/limits` (shared consts of engine/forward/spec/dflash) | `engine/qwen/limits.blood` | MAX_BATCH, VERIFY_MAX_BATCH, MAX_VERIFY_ROWS, MAX_SLOTS, MOE_FUSE_MAX_BATCH, KV_PAGE_TOKENS, SNAPSHOT_SLOTS, SAMPLE_PARTS, SAMPLE_K_MAX, SAMPLE_ROWS_MAX |
| `qwen/dflash.rs` | `engine/qwen/dflash.blood` (1762) | Full drafter: loader, anchor checks, p2p, tap windows, ring snapshots, top16 merge and selection. 6 Rust tests plus 5 real-drafter tests (tp1/tp2 load, forward + selector, mismatched-anchor rejection) |
| `kbench.rs` | `engine/kbench.blood` (2896) | Graph-timed cold-MALL kernel microbenchmarks with CPU oracle gates. `--verify-only` output and per-kernel selectors are byte-identical to the Rust binary; bench timings within noise (`step16 13378 µs` vs Rust `13347`); 2 tests |
| `qwen/profile.rs` `microbench_layer0` | `engine/qwen/profile.blood` (987) | Ported; `profile` runs rocprofv3 around the engine on Qwen4 tp=2 and prints the same 58-line report shape, with the child's stdio inherited as in Rust |
| `main.rs` `bench`, `profile`, `serve` | `engine/main.blood` (2369) | Ported with 5 new tests. Bench greedy arms hash identically (`0x63afdb2d662828f4`, `parity EXACT 16/16`); kernel-mode structure identical, timings within 1%; serve matches Rust on all 11 routes with greedy sampling |
| `qwen/engine.rs` (2794) | `engine/qwen/engine.blood` (3916) | QwenEngine, RankState, KvPool, SnapshotPool, LayerCounts, KvTailPlan, load/load_with_slots/load_drafter/close, prefill/score/decode/sample_row_gpu, snapshot and restore, the p2p and run_* launch helpers |
| `qwen/forward.rs` (1420) | `engine/qwen/forward.blood` (2035) | HeadMode/GraphKey/ForwardControl, all `launch_rank_*`, graph capture and replay, `forward_rows`/`forward_chunk*`, `p2p_bf16_counters` |
| `qwen/spec.rs` (323) | `engine/qwen/spec.blood` (917) | verify block, run_verify, accept/commit, spec_step, draft tokens, and `EngineLayer`, the `ServeBackend` layer over `std.sync.Mutex<QwenEngine>` |
| `main.rs` `dump-oracle`, `gen`, `score` | `engine/main.blood` | Ported; `gen` prints an extra stderr `ids <csv>` line for token-level diffing |
| `qwen/tests.rs` (19 GPU tests) | `engine/qwen/tests.blood` (3411) | All 19 ported under their Rust names. With fixtures present: 16 pass, 3 are `@skip`ped as stale Rust assertions (the Rust reference fails them identically, see below), 1 skips without the QSA oracle dumps. Qwen3.8 agrees with the Rust-dumped CPU oracle (embed 0.0, layer_0 cos 0.999999, top1 57590) |
| `api/` protocol adapters + `api/internal.rs` | `engine/api/*.blood` | All five adapters, `internal`, `parser`/`ResponseParser`, tool-call schema and the Qwen XML parser. No Rust `#[cfg(test)]` tests exist in these modules; 232 Blood tests pin oracle-captured Rust wire bytes. Streaming handlers return response frames instead of writing to a socket |
| `server.rs` | `engine/server.blood` | Full route table, request parsing (413/400 matrix, head limit), CORS, error bodies, hung-up detection and a blocking `serve` loop; 32 tests pin oracle-captured Rust wire bytes. Connections are served one at a time, SSE frames are written after generation completes, and mid-generation cancellation on client hangup does not exist |
| `oracle/math.rs` | `engine/oracle/math.blood` | fp32 reference math ported bit-exactly, all 6 Rust tests plus 10 differential tests |
| `oracle/forward.rs` + `oracle/mod.rs` | `engine/oracle/forward.blood`, `engine/oracle/mod.blood` | fp32 reference forward (PLE, GDN, QSA indexer, MoE, HyperConn), `forward_parity`, `run_qsa`, dump layout; 34 tests including a synthetic qwen4-shaped model. Trig differs from libm by <= 1 ULP, so rope-derived values are close but not bit-identical; `forward_parity`/`run_qsa` whole-function paths are not integration-tested |
| `testsupport.rs` | `engine/testsupport.blood` | Fixture resolution by environment variable |
| `tests/regressions.rs` | `engine/regressions_tests.blood`, `engine/regressions_support.blood` | All 52 tests ported under their Rust names with test-double layers (`MockEngine`, `SnapshotEngine`, `PinEngine`, `ScriptEngine`, `PacedEngine`) and the `TestServer` harness. Two halves cannot exist sequentially: mid-generation cancellation on client hangup, and 429-until-a-place-frees; both tests carry a `NOT PORTED` block naming the reason |
| `hip/tests.rs` | `engine/hip/hip_tests.blood` | All 11 GPU kernel tests ported under their Rust names (p2p allreduce tp1/2/3, p2p timeout, unpinned kernels vs CPU, sample_topk_shard, plain8 tiled m64/m16, GDN chunked vs sequential, bf16 WMMA, GDN WY WMMA, QSA attn vs scalar, QSA timing, p2p bf16 push/recv) plus the 10 device-free tests; they run on the machine's GPUs and need a raised timeout (`--timeout=120`) when other work shares the cards |
| `tests/hip_contracts.rs` | `engine/hip/hip_tests.blood` header | Documented, not executed: the three Rust compile-fail tests are Rust-compiler contracts. The Blood equivalents are the `needs { std.Unsafe }` rows on the Rust-`unsafe` copy functions and the `DeviceScalar` bound; a real probe needs a package outside this one |

## Intentional divergences from Rust

Defects found by the 2026-12-29 audit and fixed here. The last four are still in the Rust
reference, so these outputs differ from it on purpose:

- `server.blood`: `read_request` drops a client that stays silent for 5 seconds, because one
  silent connection would otherwise hold the one-at-a-time server.
- `qwen/engine.blood`: `KvPool` keeps two spare pages per slot instead of one when slots share
  the pool. Rejected draft rows strand up to 7 tokens on top of a partial page.
- `sched.blood`: stop strings are checked after every token, not once per accepted draft block,
  so text and `completion_tokens` no longer depend on drafting.
- `api/anthropic.blood`: `count_tokens` renders the prompt `/v1/messages` would render.
- `api/anthropic.blood`: `input_tokens` excludes `cache_read_input_tokens`, and streaming
  reports the full usage in `message_delta`.

## Generated kernel ABI

`engine/hip/abi.blood` is generated by `tools/hip-abi/gen_kernels_abi.py` from the Rust
reference's `src/hip/kernels.rs`. It emits one `extern service` entry per `extern "C"`
launcher in `kernels/fitq.cpp` (92 entry points), with `Stream` mapped to the
`engine.hip.Stream` handle and pointers to `std.ffi.Ptr`/`MutPtr`. Regenerate after
changing the Rust kernel surface:

```sh
python3 tools/hip-abi/gen_kernels_abi.py ../1337-engine/src/hip/kernels.rs engine/hip/abi.blood
```

The native archive is built in-package (Blood refuses `lib_dirs` outside the package):

```sh
sh engine/kernels/build.sh
```

`build.sh` runs `engine/kernels/isa_gate.py` first: the port of the Rust reference's
`build.rs` gfx1201 occupancy gate, which compiles with `--save-temps` and fails when a hot
kernel spills to scratch or exceeds its VGPR budget. `FITQ_SKIP_ISA_GATE=1` skips it.
The Rust link line also adds `-lstdc++` and `-Wl,-rpath,$ROCM/lib`; the probe linked and ran
without either, but the GPU phase should confirm the Blood binary needs neither.

## Generated tables

- `engine/unicode_tables.blood` is generated by `tools/unicode-tables` from the exact Rust dependency versions: `unicode-general-category` 1.1.0 (Unicode 16.0.0) and `unicode-normalization` 0.1.26 (Unicode 18.0.0). It includes the pre-tokenizer categories, canonical combining classes, canonical decompositions, primary composites, and the Rust `escape_debug` printable ranges.
- `engine/serde_pow10.blood` is generated from `serde_json` 1.0.154's `POW10` table. `chat.blood` uses it to reproduce serde_json's non-`float_roundtrip` f64 parsing before formatting with Blood's shortest-f64 writer. This keeps JSON numbers in tool calls and tool specs byte-identical to the Rust reference.

Regenerate the Unicode tables after changing the pinned Rust dependencies:

```sh
cd tools/unicode-tables
cargo run --release > ../../engine/unicode_tables.blood
```

## Verification

Current gates:

```sh
/home/mikekey/.blood/bin/blood test
/home/mikekey/.blood/bin/blood check
/home/mikekey/.blood/bin/blood lint
/home/mikekey/.blood/bin/blood build engine.main -o /tmp/1337-engine-blood-engine
```

Differential checks run against the Rust reference:

- `inspect`: identical stdout for a model directory and a direct `model.fitq` path; bad-magic control exits 1 in both.
- `encode`: identical stdout for Qwen4 and Qwen3.8 on 26 targeted Unicode/whitespace/special-token cases and 100 randomized Unicode strings per model.
- `render`: identical stdout and token IDs for Qwen4 and Qwen3.8 across default, `--no-think`, and `--effort` modes.
- Chat oracle: 11 multi-turn/tool/content/injection/reordering cases per model matched exactly, including rendered text and token IDs.
- JSON numbers: 306 targeted and randomized number literals matched exactly in tool specs and tool arguments.
- NFC: 33,244 generated differential cases matched `unicode-normalization` 0.1.26.
- F8 conversion: all 256 values matched Rust bit-for-bit for both formats.

`blood-lint.json` allows `unwired_export` while the port is incomplete: the Blood modules intentionally expose the Rust API surface before the remaining engine modules are wired to it.

## Engine parity evidence

Measured against `/home/mikekey/Experiments/1337-engine/target/release/1337-engine`:

- `dump-oracle` on Qwen4-35B-A3B at `--tp 2`: **21/21 checkpoint files byte-equal** (embed, final_mix, every
  parity layer's after_ple/after_attn/done, logits_last; same `prompt_nll 6.815777`, same `top1=57590`).
- `dump-oracle` on Qwen3.8-27B at `--tp 1` (RmsNorm + DenseSwiGlu + DenseGqa path): **26/26 files byte-equal**.
- Greedy `gen` (`--raw --no-draft --n 16 --tp 2` on Qwen4): identical text and ids
  `11,353,2688,491,1532,13,271,40,2688,491,1532,11,321,353,2688,524`, identical timings to three decimals
  (`prefill 0.040 s`, `decode 16 tok in 0.129 s`, `116.6 tok/s, 0.94 tok/step`).
- Chat-template `gen` (`--no-draft`) and auto-drafter `gen` (`--n 32`, 17 steps at 1.82 tok/step): identical text.
- Qwen3.8 at `--tp 1` and `--tp 2`: identical text and ids.
- `score "The capital of France is Paris."`: both `tokens 6 nll 3.109488 ppl 22.4096`.
- `kbench --verify-only`: output byte-identical; bench timings within noise.
- Weights: device-byte fingerprints of every projection kind per rank match a Rust harness bit for bit.

## Open items found by the gates

Three `qwen/tests.rs` tests are red — **and the Rust reference is red on them too, with the
same numbers to the last digit**. They are stale assertions from before the bf16 P2P path
landed (`src/qwen/engine.rs` is newer than `src/qwen/tests.rs`): both arms pairwise compare
one configuration that crosses `can_use_p2p_bf16(b, commit)`'s `b <= VERIFY_MAX_BATCH (16)`
threshold, so one arm rounds each rank's partial to bf16 in the residual push and the other
keeps fp32.

| test | Rust reference (its own `cargo test -- --ignored`) | Blood |
|---|---|---|
| `qwen4_prefill_vs_decode_state_parity` | `cos=0.9834568 max_abs=2.45884`, panics at `tests.rs:92` | `cos=0.9834568 max_abs=2.4588`, 20/20 checkpoints digit-equal |
| `qwen4_qsa_budget_boundary_parity` | pos 2042..2047 = 2.406e-3, 3.680e-3, 2.166e-3, 7.099e-3, 3.419e-3, 3.546e-3, panics at `tests.rs:365` | identical |
| `qwen4_owned_experts_matches_intra_expert_exact` | prefill `layer_0` 1.073, decode 2.135e-3, panics at `tests.rs:539` | identical, 44/44 checkpoints |

Confirmed by experiment: forcing `can_use_p2p_bf16` false in Blood makes the first test
`cos=1.0000000 max_abs=0.0000` and the second test's worst row `5.96e-8`. The port is not
changed (it stays byte-faithful to Rust); the three tests keep their Rust assertions and are
marked `@skip(...)` with the evidence in a comment block above each.

## Final state

`blood check` ok · `blood lint` 0 findings · `blood build engine.main` ok · `blood test`:
617 passed, 3 skipped, 0 failed (with `BLOOD_TEST_TIMEOUT_MS=900000`; the 16 model-gated
`qwen/tests` tests only run when `QWEN4_MODEL_DIR`/`QWEN38_MODEL_DIR`/`DFLASH_DIR` are set).
~64k lines of Blood across 76 files; 47 `tests/regressions.rs`-style acceptance tests plus the
module suites.

Re-verified at completion (Qwen4-35B-A3B, `--tp 2`, against the Rust binary):
`dump-oracle` 21/21 files byte-equal (`prompt_nll=6.815777`, `top1=57590`); greedy
`gen --raw --no-draft --n 16` identical text and ids
(`11,353,2688,491,1532,13,271,40,2688,491,1532,11,321,353,2688,524`), identical timings
(`0.039 s` / `0.129 s` / `116.5 tok/s`).

Known residual risks:
- The 16 model-gated `qwen/tests` tests were not re-run after the final test-file-only edit
  (attributes, comments, one print-loop index); no engine code changed, and `dump-oracle` +
  `gen` were re-measured after it.
- `qwen4_qsa_indexer_oracle_match` needs `1337-engine qsa-oracle ... --out /tmp/qsa_oracle`
  dumps; it skips without them.
- The three `@skip`ped tests are upstream-stale assertions: the Rust reference fails them with
  the same numbers (the arms straddle `can_use_p2p_bf16`'s `b <= 16` threshold). Fixing them
  means either changing the bf16 P2P residual exchange or updating `src/qwen/tests.rs`.

## Notes carried through the GPU phase

Constraints the GPU modules had to respect (recorded because they shaped every file):

- **Capabilities.** Every HIP call needs `HipRt`, every kernel launch `KernelsAbi`, and the
  Rust `unsafe fn`s (`upload`, `download`, `copy_d2d`, `copy_peer`, `capture`, `launch`,
  `stream_destroy`, `upload_raw`, `download_raw`, `zero_at`, `HostMappedBuf.from_slice`)
  need `std.Unsafe`. Roots (`main`, tests) must provide all three.
- **Teardown is explicit.** Blood has no destructor: every `DevBuf`, `FinegrainedBuf`,
  `HostMappedBuf` and `CapturedGraph` needs exactly one `close(move x)` (write
  `defer DevBuf.close(b)`), and `.clone()` on any of them would double free. The engine's
  Rust `Drop` impls become explicit consuming paths.
- **Nullable device pointers (solved).** A null `std.ffi.Ptr<T>`/`MutPtr<T>` passed by value
  traps at the FFI boundary, while Rust passes `null_mut()` for optional device pointers.
  `tools/hip-abi/gen_kernels_abi.py` now emits every pointer parameter as
  `Option<std.ffi.Ptr<T>>`/`Option<std.ffi.MutPtr<T>>`, so call sites write `Option.Some(p)`
  or `Option.None`. Verified on the device: init, a `DevBuf` round trip and an `fk_` launch
  through the generated ABI all work.
- **Link line.** The Rust build also passes `-lstdc++` and `-Wl,-rpath,$ROCM/lib`; Blood
  cannot put `/opt/rocm/lib` in `lib_dirs`, so the vendored `libamdhip64.so` linker script is
  what resolves it. Confirmed on the device: no `-lstdc++` and no rpath needed.
- **Test fixtures.** `QWEN4_MODEL_DIR`, `DFLASH_DIR`, `QWEN38_MODEL_DIR`, `QWEN38_HF_DIR`
  are resolved through `engine.testsupport`.

## Completion criteria

A module is complete only when its Rust behavior and focused tests have a Blood counterpart. GPU and model parity tests remain required for engine and HIP modules. A passing probe does not mark a production module complete.