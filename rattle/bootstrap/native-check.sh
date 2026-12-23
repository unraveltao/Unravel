#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Rebuild the small bootstrap compiler twice, or build a full development
# compiler once. Both checks run on HEAD or a specified Git tree.
# Keep the host compiler, original sources and previous results intact.
set -euo pipefail
cd "$(dirname "$0")/../.."
seed=$(realpath -e rattle/build/unravel)
checker=$(realpath -e "${ANTT:-antt/target/release/antt}")
full=false
if [[ ${1:-} == --full ]]; then full=true; shift; fi
if (( $# > 1 )); then echo 'usage: native-check.sh [--full] [REVISION]' >&2; exit 2; fi
revision=$(git rev-parse --verify --end-of-options "${1:-HEAD}")
out=$(mktemp -d "${TMPDIR:-/tmp}/unravel-native-XXXXXXXX")
echo "Native bootstrap workspace: $out"
echo "$revision" > "$out/revision"
# Check the tracked names themselves. Do not translate legacy paths here.
git archive "$revision" |
    tar --keep-old-files -xf - -C "$out"
legacy=$(find "$out/rattle/compiler" "$out/rattle/library" -path '*/src/*.rt' -print -quit)
if [[ -n $legacy ]]; then
    echo "Legacy source in the native tree: $legacy" >&2
    exit 1
fi
cd "$out/rattle"
source bootstrap/steps.sh
mkdir -p build/cargo/release
install -m755 "$checker" build/cargo/release/antt
install -m755 "$seed" build/seed
sha256sum build/seed build/cargo/release/antt
generate_sources

# Keep only one compiler process active at a time.
compile_native() {
    local compiler=$1 stage=$2 target=$3 crate file kind
    mkdir "$stage"
    crates "$target" > "$stage/crates"
    while read -r crate; do
        file=$(root "$crate")
        [[ -f "$file" && "$file" == *.u ]] ||
            { echo "Missing or ambiguous native crate root: $crate ($file)" >&2; return 1; }
        echo "$file" >> "$stage/roots"
        echo "$stage: $crate"
        for kind in interface codegen-interface object; do
            source_step "$compiler" "$stage" "$crate" "$kind" </dev/null
        done
    done < "$stage/crates"
}

if "$full"; then
    # Use the installed Unravel seed directly. Limit Rust codegen memory
    # without changing the settings for the release bootstrap.
    compile_native build/seed build/stage2 compiler/cli/rattle
    source_step build/seed build/stage2 compiler/antt shims
    step build/seed build/stage2 rattle imports build/stage2/*.object
    build_image --jobs 1 --config profile.release.lto=false \
        --config profile.release.codegen-units=16 --config profile.release.opt-level=1
    link build/seed build/stage2 rattle --image "$image"
    install -m755 build/stage2/rattle build/unravel
    sha256sum build/unravel
    # Supply the native library roots from this snapshot to the new CLI.
    libraries=()
    for crate in $(crates library/std); do
        arg="$(name "$crate")=$(root "$crate")"
        for dep in $(dependencies "$crate"); do arg+=",$(name "$dep")"; done
        libraries+=("$arg")
    done
    build/unravel build --unproved --threads 1 --crate-name app --output build/hello \
        --library-crates core,os,access,heap,global,alloc,std "${libraries[@]}" \
        app=../examples/hello-world/main.u,core,std
    build/hello > build/hello.txt
    diff -u <(printf 'Hello, world!\n') build/hello.txt
    cat build/hello.txt
    exit 0
fi

compiler=build/seed
for stage in build/first build/second; do
    compile_native "$compiler" "$stage" compiler/cli/bootstrap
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
