#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Build and optionally reproduce the small or full development compiler
# from HEAD or a specified Git tree.
# Keep the host compiler, original sources and previous results intact.
set -euo pipefail
cd "$(dirname "$0")/../.."
seed=$(realpath -e rattle/build/unravel)
checker=$(realpath -e "${ANTT:-antt/target/release/antt}")
mode=small
case ${1:-} in
    --full|--full-rebuild) mode=$1; shift ;;
esac
if (( $# > 1 )) || [[ ${1:-} == --* ]]; then
    echo 'usage: native-check.sh [--full|--full-rebuild] [REVISION]' >&2
    exit 2
fi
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

compile_full() {
    local compiler=$1 stage=$2
    compile_native "$compiler" "$stage" compiler/cli/rattle
    source_step "$compiler" "$stage" compiler/antt shims
    step "$compiler" "$stage" rattle imports "$stage"/*.object
}

if [[ $mode != small ]]; then
    compiler=build/seed
    if [[ $mode == --full-rebuild ]]; then
        compile_native "$compiler" build/first compiler/cli/bootstrap
        link "$compiler" build/first bootstrap
        compiler=build/first/bootstrap
    fi

    compile_full "$compiler" build/stage2
    # Limit Rust codegen memory without changing release bootstrap settings.
    build_image --jobs 1 --config profile.release.lto=false \
        --config profile.release.codegen-units=16 --config profile.release.opt-level=1
    link "$compiler" build/stage2 rattle --image "$image"
    compiler=build/stage2/rattle

    if [[ $mode == --full-rebuild ]]; then
        compile_full "$compiler" build/rebuilt
        # The shared Rust image is valid only for exactly these two inputs.
        for file in antt.shims rattle.imports; do
            cmp "build/stage2/$file" "build/rebuilt/$file"
        done
        link "$compiler" build/rebuilt rattle --image "$image"
        sha256sum build/{stage2,rebuilt}/rattle
        diff --recursive --brief build/stage2 build/rebuilt
        echo "Full baseline compilers match. This is a seeded build without proof checking."
        compiler=build/rebuilt/rattle
    fi
    install -m755 "$compiler" build/unravel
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
