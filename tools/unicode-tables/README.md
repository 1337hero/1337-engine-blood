# Unicode table generator

Development-time only. Generates `engine/unicode_tables.blood` from the exact
Unicode crate versions used by the Rust reference:

- `unicode-general-category` 1.1.0 (Unicode 16.0.0)
- `unicode-normalization` 0.1.26 (Unicode 18.0.0)

```sh
cd tools/unicode-tables
cargo run --release > ../../engine/unicode_tables.blood
```

The generated Blood file is checked in so building the engine does not need
Rust or network access.