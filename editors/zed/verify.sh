#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
cd "$(dirname "$0")/../../rattle"
file=$(realpath -e -- "${ZED_FILE:?Select a saved .u file in Zed}")
# Never run a build file from an arbitrary folder opened in Zed. Verification
# must use the real package on disk, not a stale copy of the active source.
case "$file" in
    "$PWD/examples/unravel_verified/src/main.u") target=//examples/unravel_verified:unravel_verified ;;
    "$PWD/examples/unravel_rejected/src/main.u") target=//examples/unravel_rejected:unravel_rejected ;;
    *) echo 'No registered proof target for this file. See editors/zed/README.md.' >&2; exit 2 ;;
esac
bazel=build/tools/bazel-9.3.1
if [[ ! -x $bazel ]]; then bazel=bazel; fi
if [[ ${1:-} == --query ]]; then
    echo 'Checking the target only. No proof is being run.'
    exec "$bazel" --batch query "$target"
fi
echo "Verifying $target with Bazel (one job). A cold proof build may need 16 GiB."
exec "$bazel" --batch build --jobs=1 "$target"
