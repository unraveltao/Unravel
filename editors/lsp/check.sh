#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
source editors/toolchain.sh

# Check unsaved text without exposing the workspace, network or a runnable output.
exec /usr/bin/bwrap --die-with-parent --unshare-all --clearenv \
    --ro-bind rattle/build/unravel /compiler --ro-bind rattle/library /rattle/library \
    --dev /dev --proc /proc --tmpfs /tmp --dir /src --ro-bind-data 0 /src/main.u \
    /compiler build --unproved --threads 2 --crate-name app --output /tmp/check \
    "${libraries[@]}" app=/src/main.u,core,std
