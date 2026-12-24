#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Exercise the CI handoff without running the compiler or building AnTT.
set -euo pipefail
cd "$(dirname "$0")"
tool="$PWD/checkpoint.sh"
work=$(mktemp -d)
echo "Checkpoint test directory: $work"
cd "$work"
revision=0123456789abcdef0123456789abcdef01234567
printf 'first compiler\n' > input

reject() {
    local reason=$1
    shift
    if bash "$tool" "$@" >message 2>&1; then
        echo "Unexpected success: $*" >&2
        exit 1
    fi
    grep -Fq "$reason" message || { cat message >&2; exit 1; }
}

digest=$(bash "$tool" pack input "stage one" "$revision")
[[ $digest =~ ^[0-9a-f]{64}$ ]]
cmp input "stage one/bootstrap"
# Downloaded artifacts may lack the execute bit. Verification only reads them.
chmod 644 "stage one/bootstrap"
bash "$tool" verify "stage one" "$revision" "$digest"
reject 'already exists' pack input "stage one" "$revision"
reject 'revision mismatch' verify "stage one" "1${revision:1}" "$digest"
reject 'invalid expected digest' verify "stage one" "$revision" short
reject 'manifest digest mismatch' verify "stage one" "$revision" "$(printf '%064d' 0)"

printf 'modified\n' >> "stage one/bootstrap"
reject 'file digest mismatch' verify "stage one" "$revision" "$digest"
printf 'modified\n' >> "stage one/SHA256SUMS"
reject 'manifest digest mismatch' verify "stage one" "$revision" "$digest"

touch empty
reject 'nonempty regular file' pack empty output "$revision"
ln -s input linked
reject 'nonempty regular file' pack linked output "$revision"
digest=$(bash "$tool" pack input fresh "$revision")
mv fresh/bootstrap saved
reject 'nonempty regular file' verify fresh "$revision" "$digest"
ln -s ../saved fresh/bootstrap
reject 'nonempty regular file' verify fresh "$revision" "$digest"
echo "Checkpoint handoff tests passed."
