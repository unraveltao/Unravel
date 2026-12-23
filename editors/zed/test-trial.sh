#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Check saved two-module programs outside any registered Bazel package.
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p rattle/build/zed-unravel
dir=$(mktemp -d "$PWD/rattle/build/zed-unravel/trial-test-XXXXXXXX")
echo "Trial inputs and logs: $dir"
example=rattle/examples/unravel_verified/src
cp "$example/math.u" "$dir/math.u"
cp "$example/main.u" "$dir/positive.u"
sed 's/result ≡ 42/result ≡ 43/' "$dir/positive.u" > "$dir/negative.u"

ZED_FILE="$dir/positive.u" bash editors/zed/verify.sh --trial 2>&1 | tee "$dir/positive.log"
grep -Fq 'passes its trial' "$dir/positive.log"
if ZED_FILE="$dir/negative.u" bash editors/zed/verify.sh --trial > "$dir/negative.log" 2>&1; then
    echo "The false postcondition passed its trial." >&2
    exit 1
fi
cat "$dir/negative.log"
grep -E 'goal returns.*result ≡ 43' "$dir/negative.log"
grep -F '= `42`' "$dir/negative.log"
echo "Application contract trials passed, including the expected counterexample."
