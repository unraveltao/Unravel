#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
cd "$(dirname "$0")/../.."
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$PWD/rattle/build/lsp-target}"
export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}"
export UNRAVEL_LSP_PATH="$PWD/rattle/build/unravel-lsp"
if [[ -z ${WSL_EXE:-} ]]; then WSL_EXE='C:\Windows\System32\wsl.exe'; fi
export WSL_EXE
test -f "$(wslpath -u "$WSL_EXE")" || { echo 'Set WSL_EXE to the full Windows path of wsl.exe.' >&2; exit 1; }
export UNRAVEL_PROJECT="$PWD"
mkdir -p rattle/build/zed-unravel
cargo build --locked --manifest-path editors/lsp/Cargo.toml
cargo build --locked --release --target wasm32-wasip2 --manifest-path editors/zed/Cargo.toml
timeout 60 python3 editors/lsp/test_stdio.py "$CARGO_TARGET_DIR/debug/unravel-lsp"
install -m755 "$CARGO_TARGET_DIR/debug/unravel-lsp" "$UNRAVEL_LSP_PATH"
install -m644 "$CARGO_TARGET_DIR/wasm32-wasip2/release/unravel_zed.wasm" rattle/build/zed-unravel/extension.wasm
