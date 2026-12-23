#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Only for a fresh GitHub-hosted runner.
set -euo pipefail
test "$(uname -m)" = x86_64
grep -qw avx2 /proc/cpuinfo
nproc
free -h
df -h / /mnt
sudo mkdir -p /mnt/unravel-ci/src
sudo chown -R "$USER" /mnt/unravel-ci
available=$(df --output=avail -B1G /mnt | tail -1 | tr -d ' ')
swap_gib=$((available - 22))
if (( swap_gib > 24 )); then swap_gib=24; fi
if (( swap_gib < 16 )); then
  echo "The runner has insufficient scratch storage for the source bootstrap and at least 16 GiB of swap." >&2
  exit 1
fi
sudo fallocate -l "${swap_gib}G" /mnt/unravel-ci/swapfile
sudo chmod 600 /mnt/unravel-ci/swapfile
sudo mkswap /mnt/unravel-ci/swapfile
sudo swapon /mnt/unravel-ci/swapfile
free -h
sudo apt-get update -qq
sudo apt-get install -y --no-install-recommends build-essential musl-tools zstd
git archive "$GITHUB_SHA" | tar -xf - -C /mnt/unravel-ci/src
cd /mnt/unravel-ci/src/antt
rustup target add x86_64-unknown-linux-musl
rustc --version
