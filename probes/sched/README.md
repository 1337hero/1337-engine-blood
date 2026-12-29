# blood-sched-probe

Port of a vertical slice of 1337-engine's `src/sched.rs` into Blood 0.0.25, to judge how the
scheduler writes in Blood. Not a benchmark of the GPU path (that is `../blood-hip-probe`).

## What is ported

`sched.blood` (555 lines) — `StepMode`/`SampleTopK`, the `Engine` service boundary,
`Job`/`Event`/`Done`, `Config`, `Slot`, `Active`, and `Driver`: admit with cached-prefix reuse,
chunked prefill that alternates with decode, batched decode with `draft → verify → accept`,
emit/finish, `reserved`/`free`/`make_room`, fault stop.

`engines.blood` (202 lines) — `FakeEngine` (mirrors `tests/regressions.rs`'s mock),
`ScriptedEngine` driven by a `TokenScript` service, `FaultyEngine`, and an `EngineSpy` service
for assertions.

`sched_tests.blood` (185 lines) — 6 `test`s + 1 property test.

## Omitted vs the Rust driver

Snapshot pool, logprobs, stop strings and UTF-8 hold-back, text decoding (events carry token
ids), timings, job channels/cancellation/queue capacity, tokenizer.

## Commands

```
blood check && blood test && blood lint && blood build
```

## Findings

- 7/7 tests pass, `blood lint` 0 findings, `blood build` ~1.0 s, `blood test` ~0.5 s with
  unchanged-test caching.
- `provide { ScriptSeq, ScriptedEngine }` — test-specific script data as a service layer; the
  compiler topologically sorts the two. No trait object, no generic, no `Arc<Mutex<_>>` in tests.
- Property test is a signature change: `test "..." (seed: u64, mut random: std.Tape)`; runs on
  the BIR VM.
- Main friction: `is .Some(a)` copies the payload, so mutating an `Option<Active>` slot field
  needs `std.mem.take` → mutate → put back. Six of those, three just for `x += 1`.
- `for x in v` borrows; consuming a `Vec` needs `clone()`/drain/`reverse` + `pop`.
- Layer constructor args are refused (`unsupported construct: layer_step`), so a scripted engine
  takes its data through a second service layer instead.
- No `Vec.starts_with`, no `VecDeque`; `pop` fails `NotFound` instead of returning `Option`.
