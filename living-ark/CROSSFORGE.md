# Crossforge crossing 001 — portable JavaScript to Rust

Open Workshop and choose **Cross to Rust**. Select one UTF-8 `.js` or `.mjs`
file. **No** translates without running or compiling anything. **Yes** requests
a native proof: Cargo builds the dependency-free Rust project offline, then
Node.js and the compiled Rust program run locally and their stdout is compared.

The resulting project lives under `workshop/crossforge/js-to-rust-<id>` and
contains the exact selected `source.js`, `Cargo.toml`, generated `src/main.rs`,
and a receipt. A second receipt is written beside the project. Receipts record
source/output hashes, tool versions, compilation state, exit states, and hashed
stdout/stderr—not captured program text. Translation never uploads anything.

Portable JavaScript profile 001 supports:

- UTF-8 scripts up to 1 MiB; `const` and `let` scalar variables;
- numbers, strings, booleans, `null`, `undefined`, arithmetic and comparisons;
- self-contained top-level function declarations, direct calls and `return`;
- blocks, `if` / `else`, `while`, assignment, `&&` and `||`;
- `console.log`, `Number`, `String`, and `Math.abs/floor/ceil/round/max/min/pow`.

It intentionally rejects arrays, objects, classes, imports, promises, async,
DOM/browser APIs, Node APIs, callbacks, higher-order functions, template
strings, nested functions, `var`, increment operators and unknown runtime calls.
Loose equality (`==` / `!=`), function values, outer-variable capture and name
shadowing are also refused in crossing 001; use strict equality (`===` / `!==`).
An unsupported construct reports its line and column rather than inventing a
translation. This is a semantic subset crossing, not a universal JavaScript
converter and not yet idiomatic typed Rust optimization.

The generated Rust includes a tiny `JsValue` compatibility layer so JavaScript
values and operators retain their familiar behavior. It has no Cargo
dependencies, build script or network fetch. Native proof requires Node.js plus
Rust/Cargo in PATH. When either tool is absent, the translated project remains
usable and the receipt accurately records that proof was not completed.

Behavior proof compares normalized stdout. Matching output is strong evidence
for the exercised path, not a proof for every possible input or unexecuted
branch. Timeouts, nonzero exits and mismatched output are retained as results.
