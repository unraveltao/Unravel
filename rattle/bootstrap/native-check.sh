#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Rebuild the small bootstrap compiler twice from a clean snapshot of HEAD.
# Keep the host compiler, original sources and previous results intact.
set -euo pipefail
cd "$(dirname "$0")/../.."
seed=$(realpath -e rattle/build/unravel)
checker=$(realpath -e "${ANTT:-antt/target/release/antt}")
revision=$(git rev-parse --verify HEAD)
out=$(mktemp -d "${TMPDIR:-/tmp}/unravel-native-XXXXXXXX")
echo "Native bootstrap workspace: $out"
echo "$revision" > "$out/revision"
# GNU tar refuses to overwrite a .u file if both extensions already exist.
git archive "$revision" |
    tar --keep-old-files --transform='flags=rs;s|^\(.*/src/.*\)\.rt$|\1.u|' -xf - -C "$out"
cd "$out/rattle"
source bootstrap/steps.sh
mkdir -p build/cargo/release
install -m755 "$checker" build/cargo/release/antt
install -m755 "$seed" build/seed
sha256sum build/seed build/cargo/release/antt
generate_sources

crates compiler/cli/bootstrap > build/crates
while read -r crate; do
    file=$(root "$crate")
    [[ -f "$file" && ( "$file" == *.u || "$file" == build/compiler/*/src/lib.rt ) ]] ||
        { echo "Missing or ambiguous native crate root: $crate ($file)" >&2; exit 1; }
    echo "$file"
done < build/crates > build/roots

# One compiler invocation at a time for memory-constrained machines.
compiler=build/seed
for stage in build/first build/second; do
    mkdir "$stage"
    while read -r crate; do
        echo "$stage: $crate"
        for kind in interface codegen-interface object; do
            source_step "$compiler" "$stage" "$crate" "$kind" </dev/null
        done
    done < build/crates
    link "$compiler" "$stage" bootstrap
    compiler="$stage/bootstrap"
done
cmp build/first/bootstrap build/second/bootstrap
sha256sum build/{first,second}/bootstrap
echo "The two bootstrap executables match. This check excludes the optimizer, prover and proof checking."

# Exercise the second compiler on an independent two-file program.
libs=core,os,access,heap,global,alloc,std
"$compiler" object --library-crates "$libs" --crate-name app --output build/app.object \
    --baseline --interface build/second/core.interface \
    --codegen-interface build/second/core.codegen-interface ../examples/unravel-first/main.u
"$compiler" link --library-crates "$libs" --crate-name app --unproved \
    --output build/program build/app.object build/second/core.object
chmod +x build/program
code=0
build/program || code=$?
echo "Two-file example returned $code (expected 42, unproved)."
test "$code" -eq 42
