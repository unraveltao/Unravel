#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail

# Zed passes the saved file through WSLENV, never as shell code.
source_file=${1:-${ZED_FILE:-}}
if [[ $source_file != /*.u || ! -f $source_file || $source_file == *,* ]]; then
    echo 'Expected an absolute path to an existing .u file without commas.' >&2
    exit 2
fi
cd "$(dirname "$0")/../.."
# Optionally use a pinned Linux checkout for fast compiler and library reads.
config=rattle/build/zed-unravel/toolchain-root
if [[ -f $config ]]; then
    IFS= read -r root < "$config"
    [[ $root == /* && -x $root/rattle/build/unravel ]] || {
        echo "Invalid Unravel toolchain in $config" >&2
        exit 2
    }
    cd "$root"
fi
out="$PWD/rattle/build/zed-unravel"
mkdir -p "$out"
exec 9>"$out/run.lock"
flock -n 9 || { echo 'An Unravel program is already running.' >&2; exit 1; }

printf 'Compiling %s (unproved)\n' "$source_file"
./unravel build --unproved --threads 2 --crate-name app --output "$out/program" \
    --library-crates core,os,access,heap,global,alloc,std \
    core=rattle/library/core/src/lib.rt \
    os=rattle/library/os/src/lib.rt,core \
    access=rattle/library/access/src/lib.rt,core,os \
    heap=rattle/library/heap/src/lib.rt,core,access,os \
    global=rattle/library/global/src/lib.rt,core \
    alloc=rattle/library/alloc/src/lib.rt,core,global \
    std=rattle/library/std/src/lib.rt,core,access,alloc,global,heap,os \
    "app=$source_file,core,std"

cd "$(dirname "$source_file")"
exec "$out/program"
