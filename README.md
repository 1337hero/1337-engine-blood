# 1337 Engine Blood

This workspace holds the Blood 0.0.25 port of 1337 Engine and the three feasibility probes that led to it.

## Layout

- `engine/`: the production port, complete: FITQ container and payload codecs, tokenizer,
  chat templates, sampler, scheduler driver, `api/` adapters, HTTP front end, fp32 CPU
  oracle, Qwen geometry, device weights loader, forward/engine/spec/dflash on the GPU,
  `kbench`, `rocprofv3` profiling, and every CLI command (`inspect`, `encode`, `render`,
  `parity`, `qsa-oracle`, `dump-oracle`, `gen`, `score`, `bench`, `profile`, `serve`,
  `kbench`).
- `engine/hip/abi.blood`: generated kernel ABI (92 entry points) for `kernels/fitq.cpp`.
- `engine/kernels/fitq.cpp` + `engine/kernels/build.sh`: the native kernel source and its build
  into `engine/vendor/lib/libfitq_kernels.a`.
- `probes/hip/`: direct HIP and native kernel FFI probe.
- `probes/parser/`: streaming Qwen reasoning and XML tool-call parser feasibility port.
- `probes/sched/`: scheduler vertical slice and scheduler model checks.
- `tools/unicode-tables/`: development-time generator for the tokenizer's Unicode tables.
- `tools/hip-abi/`: generator for `engine/hip/abi.blood` from the Rust kernel bindings.

The Rust repository at `../1337-engine` remains the reference implementation. Do not edit it for this port.

## Verification

Against `../1337-engine`'s release binary on this machine (3x Radeon AI PRO R9700, ROCm):
`dump-oracle` on Qwen4-35B-A3B at `--tp 2` writes 21/21 checkpoint files byte-identical to
Rust (`prompt_nll=6.815777`, `top1=57590`); greedy `gen` is text- and id-identical at tp 2
and on Qwen3.8 at tp 1/2, with and without the DFlash2 drafter; `score` prints the same line;
`kbench --verify-only` is byte-identical; `serve` matches Rust's bodies on all 11 routes, except
the intentional divergences listed in `PORTING.md`;
weight-loader device fingerprints match a Rust harness bit for bit. `blood test`: 617 passed,
3 skipped, 0 failed. See `PORTING.md` for the full evidence and the known residual items.

## Implemented slices

- FITQ header parsing and `inspect`, including all six CPU record kinds, packed bitstream codecs, and fp64 unrotation.
- Qwen4 `tiktoken.model` and HuggingFace `tokenizer.json` tokenizers: pre-tokenisation, byte-level BPE, NFC, added/special tokens, encoding, decoding, and ID validation.
- Qwen4 and Qwen3.8 chat templates: message normalization, tool-call/result rendering, reasoning controls, `encode_segments`, `render`, and `encode`.
- Sampler: top-k/top-p/min-p/temperature softmax over f64 weights, SplitMix64 seeding, and per-token log-probability scoring.
- Scheduler driver: admission, chunked prefill, batched decode, draft/verify/accept, prefix and snapshot reuse with a byte-budgeted snapshot pool, cancellation, stop strings with UTF-8 hold-back, logprobs, timings, device faults.
- API layer: OpenAI Chat/Completions/Responses, Anthropic Messages, llama-native paths, the streaming Qwen XML reasoning and tool-call parser, and JSON-Schema argument typing.
- HTTP front end: the full route table, request-size and Content-Length limits, CORS, error bodies, SSE framing.
- fp32 CPU oracle: PLE, gated delta network, QSA sparse indexer, MoE and hyper-connection mixing, parity checkpoints, and the QSA oracle dumps.
- Qwen geometry and shard plans, and `rocprofv3 --kernel-trace` CSV parsing.
- CLI commands: `inspect`, `encode`, `render`, `parity`, and `qsa-oracle`.

## Commands

Use Blood 0.0.25. On this machine, the executable is `/home/mikekey/.blood/bin/blood`.
The GPU tests run on the machine's cards; the raised test timeout covers contention when
other work shares them (the default is 30 s per test).

In a fresh clone, run `sh engine/kernels/build.sh` once first: it compiles the native kernels
into `engine/vendor/lib/`, which is not in git and which the Blood build and tests link against.

```sh
cd /home/mikekey/Experiments/1337-engine-blood
sh engine/kernels/build.sh
BLOOD_TEST_TIMEOUT_MS=180000 /home/mikekey/.blood/bin/blood test
/home/mikekey/.blood/bin/blood check
/home/mikekey/.blood/bin/blood lint
/home/mikekey/.blood/bin/blood build engine.main -o /tmp/1337-engine-blood-engine
```

Examples:

```sh
/tmp/1337-engine-blood-engine inspect /home/mikekey/models/fitq/qwen/Qwen4-35B-A3B-FITQ
/tmp/1337-engine-blood-engine encode /home/mikekey/models/fitq/qwen/Qwen4-35B-A3B-FITQ 'Hello, world!'
/tmp/1337-engine-blood-engine render /home/mikekey/models/fitq/qwen/Qwen3.8-27B-FITQ 'Hello' --no-think
```

The HIP probe needs ROCm and an AMD gfx1201 GPU. The other probes do not need a GPU.

## Probe status

The copied probe suites passed before they were moved into this workspace:

- HIP: 3 tests passed.
- Parser: 30 tests passed.
- Scheduler: 12 tests passed.

## Porting rule

Keep a one-to-one mapping from each Rust module to a Blood module. Port behavior and tests together. Do not call a slice complete when it only resembles the Rust implementation.

See `PORTING.md` for the module map, generated-table provenance, and current differential verification.