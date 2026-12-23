# SPDX-License-Identifier: Apache-2.0
# Sourced from trusted editor launchers, from the Unravel checkout root.
# Optionally use a pinned Linux checkout for fast compiler and library reads.
config=rattle/build/zed-unravel/toolchain-root
if [[ -f $config ]]; then
    IFS= read -r root < "$config"
    [[ $root == /* && -x $root/rattle/build/unravel ]] || {
        echo "Invalid Unravel toolchain in $config" >&2
        exit 2
    }
    cd "$root"
fi

# Pinned toolchain checkouts may still use the legacy library roots.
library_ext=u
if [[ ! -f rattle/library/core/src/lib.u && -f rattle/library/core/src/lib.rt ]]; then
    library_ext=rt
fi

libraries=(
    --library-crates core,os,access,heap,global,alloc,std
    "core=rattle/library/core/src/lib.$library_ext"
    "os=rattle/library/os/src/lib.$library_ext,core"
    "access=rattle/library/access/src/lib.$library_ext,core,os"
    "heap=rattle/library/heap/src/lib.$library_ext,core,access,os"
    "global=rattle/library/global/src/lib.$library_ext,core"
    "alloc=rattle/library/alloc/src/lib.$library_ext,core,global"
    "std=rattle/library/std/src/lib.$library_ext,core,access,alloc,global,heap,os"
)
