#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Bind a trusted stage-1 compiler to the Git revision used by both CI jobs.
set -euo pipefail

fail() {
    echo "Stage 1 checkpoint: $*" >&2
    exit 1
}

require_file() {
    [[ -f $1 && ! -L $1 && -s $1 ]] || fail "expected a nonempty regular file at $1"
}

manifest_digest() {
    sha256sum SHA256SUMS | cut -d' ' -f1
}

[[ $# == 4 ]] || fail "expected pack COMPILER DIR REVISION or verify DIR REVISION DIGEST"
case $1 in
    pack)
        require_file "$2"
        [[ $4 =~ ^[0-9a-f]{40}$ ]] || fail "invalid Git revision"
        [[ ! -e $3 && ! -L $3 ]] || fail "destination already exists: $3"
        mkdir -- "$3"
        install -m755 -- "$2" "$3/bootstrap"
        cd -- "$3"
        printf '%s\n' "$4" > revision
        sha256sum bootstrap revision > SHA256SUMS
        manifest_digest
        ;;
    verify)
        [[ $4 =~ ^[0-9a-f]{64}$ ]] || fail "invalid expected digest from the first job"
        [[ -d $2 && ! -L $2 ]] || fail "missing or linked checkpoint directory: $2"
        cd -- "$2"
        for file in SHA256SUMS bootstrap revision; do require_file "$file"; done
        [[ $(manifest_digest) == "$4" ]] || fail "manifest digest mismatch"
        # Recompute the exact two records instead of opening paths named in the download.
        sha256sum bootstrap revision | cmp -s - SHA256SUMS || fail "file digest mismatch"
        printf '%s\n' "$3" | cmp -s - revision || fail "revision mismatch, expected $3"
        echo "Verified first compiler for $3"
        ;;
    *) fail "unknown operation: $1" ;;
esac
