#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
mode=${1:-}
case "$mode" in
    --query|--plan|--trial|"") ;;
    *) echo 'Expected --query, --plan, --trial or no arguments.' >&2; exit 2 ;;
esac
file=$(realpath -e -- "${ZED_FILE:?Select a saved .u file in Zed}")
cd "$(dirname "$0")/../.."
server="$PWD/rattle/build/unravel-lsp"
# Only trials use the optional trusted Linux cache. Always copy the selected
# editor file, even when the cache has its own copy of the same example.
if [[ $mode == --trial ]]; then source editors/toolchain.sh; fi
cd rattle
case "$mode:$file" in
    --trial:*.u) target= ;;
    *:"$PWD/examples/unravel_verified/src/main.u") target=//examples/unravel_verified:unravel_verified ;;
    *:"$PWD/examples/unravel_rejected/src/main.u") target=//examples/unravel_rejected:unravel_rejected ;;
    *:*.u) target= ;;
    *) echo 'Select a saved .u source.' >&2; exit 2 ;;
esac
if [[ -z $target ]]; then
    mkdir -p build/zed-unravel
    folder=$(mktemp -d build/zed-unravel/proof-XXXXXXXX)
    "$server" --proof-package "$file" "$folder/package"
    target="//$folder/package:app"
    echo "Saved proof inputs in $PWD/$folder/package"
fi
bazel=build/tools/bazel-9.3.1
if [[ ! -x $bazel ]]; then bazel=bazel; fi
case "$mode" in
    --query)
        echo 'Checking the target only. No proof is being run.'
        exec "$bazel" --batch query "$target" ;;
    --plan)
        echo 'Inspecting proof actions only. No proof is being run.'
        exec "$bazel" --batch aquery --jobs=1 --symlink_prefix=/ "$target" ;;
    --trial)
        echo 'Checking application contracts against dependency contracts. No executable verdict.'
        exec "$bazel" --batch run --jobs=1 --symlink_prefix=/ "$target.dev" ;;
esac
echo "Verifying $target with Bazel (one job). A cold proof build may need 16 GiB."
exec "$bazel" --batch build --jobs=1 --symlink_prefix=/ "$target"
