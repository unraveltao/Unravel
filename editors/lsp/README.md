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

- In [the two-file example](../../examples/unravel-first/main.u), type
  `math::` to see the public functions in `math.u`. Hover on `answer` to see
  the signature or use Go to Definition to open the other file. Simple imports
  such as `use math::answer;` also work. The server reads direct top-level
  `mod name;` declarations and prefers other buffers open in the same server.
  Opening, editing or closing a module refreshes its callers. After an external
  disk edit, edit or reopen the caller to pick up changes.
- Hover on `value` in `let value = math::answer();` to see the return type.
  Hints cover simple annotations, typed parameters, local aliases, booleans,
  characters, suffixed integers and calls with a declared return type. They
  come from syntax. The compiler supplies actual error diagnostics. Nested
  imports, generic instantiation, methods and workspace indexing remain open.
- Changes are coalesced for 350 ms and checked serially per server. The compiler
  receives an unsaved snapshot through stdin and runs in an isolated namespace
  with no network, a read-only standard library, and transient output. No user
  program runs. Outdated results are discarded. Reported character positions
  use UTF-16, including after non-BMP characters.
- Live checks allow 1 MiB for the active file plus 1 MiB across up to 32
  direct sibling modules, with a 15-second timeout. Use ASCII module names
  other than `__root` and local regular `.u` files. Missing modules or competing
  legacy sources can prevent a check. Compiler diagnostic parsing
  depends on the current English error format. Formal proofs are a separate,
  explicit [Verify task](../zed/README.md#verify-a-contract).
- To repeat the protocol tests without rebuilding, run
  `timeout 60 python3 editors/lsp/test_stdio.py` from the project root in WSL.
