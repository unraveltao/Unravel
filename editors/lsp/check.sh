#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
helper="$PWD/editors/lsp/sandbox.py"
source editors/toolchain.sh
exec /usr/bin/python3 -I -B "$helper" "${libraries[@]}"
