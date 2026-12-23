#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
cd "$(dirname "$0")/../.."
: "${WASI_SDK_PATH:?Set WASI_SDK_PATH to your extracted WASI SDK directory}"
out=rattle/build/zed-unravel
mkdir -p "$out"
tree-sitter generate --abi 14 --js-runtime native -o "$out/src" editors/zed/grammar.js
cc -shared -fPIC -I"$out/src" "$out/src/parser.c" -o "$out/unravel.so"
parser=(-l "$out/unravel.so" --lang-name unravel)
files=(examples/hello-world/main.u examples/unravel-first/*.u rattle/examples/unravel_*/src/*.u)
cat > "$out/not-entry.u" <<'INPUT'
// fn main() {}
/* fn main() {} */
/** example fn main() {} */
fn domain() {
    println!("fn main() {}");
    let text = r#"fn main() {}"#;
}
mod nested { fn main() {} }
INPUT
queries=editors/zed/languages/unravel
tree-sitter parse "${parser[@]}" -q -s "${files[@]}" "$out/not-entry.u"
for q in "$queries"/*.scm; do
    tree-sitter query "${parser[@]}" "$q" "${files[@]}" > /dev/null
done
matches=$(tree-sitter query "${parser[@]}" "$queries/runnables.scm" "${files[@]}" "$out/not-entry.u")
[[ $(grep -c ' - run,.*text: `main`' <<< "$matches") == 4 ]] || { echo "$matches" >&2; exit 1; }
[[ $(grep -c ' - run,.*text: `ensures`' <<< "$matches") == 2 ]] || { echo "$matches" >&2; exit 1; }
if tree-sitter query "${parser[@]}" "$queries/runnables.scm" "$out/not-entry.u" | grep ' - run,'; then
    echo 'Unexpected run marker outside a top-level main' >&2
    exit 1
fi

"$WASI_SDK_PATH/bin/clang" -fPIC -shared -Os -Wl,--export=tree_sitter_unravel \
    -Wl,--max-memory=4294967296 -o "$out/unravel.wasm" -I"$out/src" "$out/src/parser.c"
