# Unravel language server

`unravel-lsp` is a local Linux LSP server. It uses the upstream
[AnTT framing and position helpers](../../antt/crates/antt-lsp/src/lib.rs).
It parses Unravel buffers with the [editor grammar](../zed/grammar.js).
AnTT's own language server continues to handle proof files separately.

## Build

Use a trusted checkout with the full compiler installed. In WSL Ubuntu,
install Rust via rustup (the repository's AnTT nightly works), a C toolchain,
Tree-sitter CLI 0.27.3 on PATH, bubblewrap, GNU coreutils and Python 3.
From the repository root run:

```sh
rustup target add wasm32-wasip2
bash editors/lsp/build.sh
```

This builds the native server and Zed bridge with Cargo lockfiles, runs the
stdio integration tests, and installs both artifacts under `rattle/build`.
It assumes Windows Zed with the Ubuntu distribution. Set `WSL_EXE` to the
absolute Windows path of wsl.exe if Windows is installed elsewhere.
The bridge embeds absolute paths at build time. Rebuild and reinstall
after relocating the checkout. See [Zed installation](../zed/README.md).
Another stdio client on Linux can start `rattle/build/unravel-lsp "$PWD"`
from the root of the trusted compiler checkout, with full-text synchronization.

## Scope

- Suggestions include built-ins, keywords, functions, simple parameters
  and local bindings. Hover and definition lookup use names in the current
  buffer. This is syntactic lookup, without workspace indexing, type-directed
  method completion, or full name resolution.
- Changes are coalesced for 350 ms and checked serially per server. The compiler
  receives an unsaved snapshot through stdin and runs in an isolated namespace
  with no network, a read-only standard library, and transient output. No user
  program runs. Outdated results are discarded. Reported character positions
  use UTF-16, including after non-BMP characters.
- Live compiler checks cover single buffers up to 1 MiB, with a 15-second
  timeout. A file needing external modules may report an incomplete check.
  Run the saved project for cross-module errors. Compiler diagnostic parsing
  depends on the current English error format. Formal proofs are a separate,
  explicit [Verify task](../zed/README.md#verify-a-contract).
- To repeat the protocol tests without rebuilding, run
  `timeout 60 python3 editors/lsp/test_stdio.py` from the project root in WSL.
