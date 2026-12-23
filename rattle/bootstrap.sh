#!/bin/bash
# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
# Modified for Unravel: native .u support and fork branding.

# Builds Unravel as build/unravel, with build/rattle retained for the existing Bazel rules.
#
#   Stage 0 is antt, which Cargo builds.
#   Stage 1 is a slow compiler with no prover, which antt builds with the reference and a proved backend.
#   Stage 2 is the whole compiler, which stage 1 builds.
#   Stage 3 is a dev build of the same, which stage 2 builds. It is fast enough to run O3.
#   Stage 4 is the same at O3, which stage 3 builds. A checked-in profile guides it; nothing is measured.
#   Stage 5 is that again, which stage 4 builds. The two have to be equal, byte for byte.
#
# Given a compiler, as in `./bootstrap.sh build/rattle`, it has that build stage 1, which is much faster.
# That compiler is then trusted, and no stage has a theorem.

set -euo pipefail

# CI splits the long source run at the first complete executable. Both
# checkpoint modes require a fresh build directory and trusted inputs.
mode=all
checkpoint=
case ${1:-} in
  --stage1-only) mode=first; shift ;;
  --from-stage1)
    [[ $# == 2 ]] || { echo "Expected one trusted first-stage compiler" >&2; exit 2; }
    mode=resume
    checkpoint=$(realpath -e "$2")
    [[ -f $checkpoint && -s $checkpoint ]] || { echo "Invalid checkpoint" >&2; exit 2; }
    shift 2 ;;
esac
(( $# <= 1 )) || { echo "Unexpected bootstrap arguments" >&2; exit 2; }
given=${1:+$(realpath "$1")}
cd "$(dirname "$0")"
source bootstrap/steps.sh

if [[ $mode == all ]]; then
  rm -rf build/stage{1..5}
  [ "$given" ] || rm -f build/rattle build/unravel
else
  for path in build/stage{1..5} build/rattle build/unravel; do
    if [[ -e $path || -L $path ]]; then
      echo "Use a fresh checkout for checkpoint builds: $path exists" >&2
      exit 1
    fi
  done
fi
mkdir -p build/stage{1..5}

# antt trusts its cache, and two builds that share one overwrite each other's modules.
export ANTT_CACHE_DIR=$PWD/build/stage1/antt-cache

echo "Stage 0"
# With a compiler given, antt has little to do, so it isn't worth optimizing fully.
build_antt ${given:+--config profile.release.lto=false --config profile.release.codegen-units=16}
generate_sources
bootstrap/mounts/generate.sh

echo "Stage 1"
if [[ $mode == resume ]]; then
  install -m755 "$checkpoint" build/stage1/bootstrap
elif [ "$given" ]; then
  compile_with_seed "$given" build/stage1
  link "$given" build/stage1 bootstrap
else
  compile_with_antt build/stage1/bootstrap
fi

require_plain_files build/stage1/bootstrap
if [[ $mode == first ]]; then
  sha256sum build/stage1/bootstrap
  exit 0
fi

echo "Stage 2"
compile_with_prover build/stage1/bootstrap build/stage2
build_image
link build/stage1/bootstrap build/stage2 rattle --image $image

echo "Stage 3"
optimize build/stage2/rattle build/stage3
link build/stage2/rattle build/stage3 rattle --image $image

for stage in 4 5; do
  echo "Stage $stage"
  optimize build/stage$((stage - 1))/rattle build/stage$stage -O3 --profile compiler/cli/rattle/profile.txt
  link build/stage$((stage - 1))/rattle build/stage$stage rattle --image $image
done

diff --recursive --brief build/stage4 build/stage5
install build/stage5/rattle build/unravel
install build/stage5/rattle build/rattle
echo "Stages 4 and 5 are equal. The compiler is build/unravel, and no theorem covers it."
sha256sum build/unravel
