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

libraries=(
    --library-crates core,os,access,heap,global,alloc,std
    core=rattle/library/core/src/lib.rt
    os=rattle/library/os/src/lib.rt,core
    access=rattle/library/access/src/lib.rt,core,os
    heap=rattle/library/heap/src/lib.rt,core,access,os
    global=rattle/library/global/src/lib.rt,core
    alloc=rattle/library/alloc/src/lib.rt,core,global
    std=rattle/library/std/src/lib.rt,core,access,alloc,global,heap,os
)
