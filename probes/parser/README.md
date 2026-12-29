# blood-qwen-xml

Full port of 1337-engine's streaming Qwen reasoning + XML tool-call parser
(`src/api/parser/qwen_xml.rs` + the schema slice of `src/api/toolcall.rs`) into Blood 0.0.25,
to judge how pure text/JSON/state-machine code writes and tests in Blood.

## What is ported

- `schema.blood` (477 lines) — `ToolSchema`, `ToolSchemas`, `declared_types`,
  `value_matches_schema`, `decode_python_literal`, `argument_value`, `collect_required_keys`,
  `accepts_arguments` over `std.json.Value`.
- `qwen_xml.blood` (668 lines) — `Thinking`, `ToolCall`, `ResponseDelta`, `Vocab`/`TokenKind`
  (stand-in for `Tokenizer::special_id` + `token_kind`), `Tokens`, line-delimited header/name/
  parameter parsing, `find_call_end`, `parse_parameter_lines` (`Strict`/`Repair`/`RepairSplit`),
  `finalize_parsed`, `parse_multi_function_block`, `parse_block_calls`, `parse_token_block`.
- `parser.blood` (475 lines) — `ThinkPhase`, `ToolScanState`, `Parser` (`new`, `text_only`,
  `push_text`, `push_special`, `finish`), `push_reasoning_with_ws_hold`, and a `main()` smoke
  exercising both token-ID and text-fallback modes.
- `qwen_xml_tests.blood` (789 lines) — all 29 `#[cfg(test)]` tests from `qwen_xml.rs` (same
  chunk-invariance harness over `[1, 2, 3, 7, 13]` Unicode chars, text-mode vs token-ID mode
  agreement, anti-spoofing, repair, CRLF, multi-byte `é`/`🚀`) plus 1 seeded random-chunk-split
  property test.

## Line-count comparison

| Slice | Rust (`1337-engine`) | Blood (`blood-qwen-xml`) | Delta |
|---|---:|---:|---:|
| Schema / argument typing (`toolcall.rs` vs `schema.blood`) | 262 | 477 | +82% |
| Parser + grammar (`qwen_xml.rs` prod vs `qwen_xml.blood` + `parser.blood`) | 777 | 1,143 | +47% |
| **Production total** | **1,039** | **1,620** | **+56%** |
| Tests (29 Rust vs 29 ported + 1 seeded Blood) | 716 | 789 | +10% |
| **Combined total** | **1,755** | **2,409** | **+37%** |

(`qwen_xml.blood` + `parser.blood` includes ~50 lines of synthetic `Vocab`/`ResponseDelta`/`main()`.)

## Commands

```sh
blood check && blood test && blood lint && blood build && ./qwen_xml
blood test -k random_chunk_splits_match_whole --seeds 200
```

## Findings (0.0.25)

- **Correctness on first run:** all 29 ported Rust tests passed on the first execution with zero
  parser bugs found (after fixing two test-file compile errors: an untyped `0.0` literal and a
  moved string). Both modes (text-fallback and token-ID) and all chunk sizes `[1, 2, 3, 7, 13]`
  matched Rust 29/29, plus 200/200 native seeds of random variable-width Unicode chunking.
- **Speed & tooling:** `blood check` 0.40 s (~6 ms cached), `blood test` 0.46 s (0.29 s cached),
  `blood test --seeds 200` 0.59 s, `blood lint` 0.07 s (0 findings), `blood build` 1.38 s cold /
  0.02 s cached → 308 KB standalone binary (`./qwen_xml` exits 0).
- **Linter signal:** `blood lint` caught real cleanups — `unmarked_copy`, `needless_clone` on
  read-borrow params, `shadowed_param`, and `unwired_export` (flagging tested `pub` functions
  not wired into `main()`).
- **Why prod code grew +56% vs Rust** (whereas `blood-sched-probe` was ~15% shorter than Rust):
  - **JSON DOM & `Option` ergonomics (`schema.blood` +82%):** `std.json.Value.get`/`at` fail
    `NotFound` rather than returning `Option`, and there is no iterator/combinator chain
    (`.and_then(...).filter_map(...).any(...)`), turning 3-line Rust chains into 15-line nested
    `match` + `while i < len` loops.
  - **Enum-field state machine mutation:** matching a field borrows/copies its payload, so
    mutating `p.think` / `p.tool_state` requires `std.mem.replace` → match → reconstruct on
    every transition.
  - **Tests stayed close (+10%):** raw strings `r#"..."#` and `"${interp}"` kept test cases
    compact; the small overhead is `Vec` construction (`push(move ...)`) and building expected
    `std.json.Value.Object` values without a `json!` macro.
- **VM caveat for `std.Tape`:** `test "..." (seed: u64, mut random: std.Tape)` only runs on the
  BIR VM, which refused tests here with `host effects require native execution` (even for pure
  parser/Map/JSON code). Plain `(seed: u64)` runs natively and executed 200 seeds in 0.59 s.
- **Offsets & UTF-8:** `std.text.find_from` returns absolute byte offsets (confirmed), and
  `std.text.decode_char` + `is_char_boundary` + `floor_char_boundary` handled multi-byte UTF-8
  (`é`, `🚀`) cleanly.
