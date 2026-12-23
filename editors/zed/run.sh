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
source editors/toolchain.sh
out="$PWD/rattle/build/zed-unravel"
mkdir -p "$out"
exec 9>"$out/run.lock"
flock -n 9 || { echo 'An Unravel program is already running.' >&2; exit 1; }

printf 'Compiling %s (unproved)\n' "$source_file"
./unravel build --unproved --threads 2 --crate-name app --output "$out/program" \
    "${libraries[@]}" "app=$source_file,core,std"

cd "$(dirname "$source_file")"
exec "$out/program"
