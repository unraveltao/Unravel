# Unravel build and verification guide

Use `.u` for new Unravel programs. Legacy `.rt` modules and Rust dialect
`.rs` files are supported for compatibility. Existing proof namespaces,
Bazel targets and internal artifact formats keep their historical names.

## Build the complete compiler from source

Use a fresh checkout on x86-64 Linux with AVX2 or in the Linux filesystem
of WSL2. Install the [build prerequisites](rattle/README.md#building-from-source)
including Rust via rustup, GCC, Bash, GNU tools and Bazelisk. The reference
resource estimate for a full bootstrap is 32 GiB of RAM and several hours.
Use a fresh checkout because the bootstrap script replaces prior stage outputs.

```sh
(cd antt && rustup target add x86_64-unknown-linux-musl)
(cd rattle && ./bootstrap.sh)
cmp rattle/build/stage4/rattle rattle/build/stage5/rattle
cmp rattle/build/unravel rattle/build/rattle
bash examples/hello-world/run.sh
```

Omit the positional compiler argument to start from source. This path builds
AnTT with Cargo, uses the AnTT reference compiler to build stage 1 and lets
the compiler build later stages. See [stages and trust assumptions](rattle/bootstrap/README.md).
For a smaller machine use the [manual workflow](https://github.com/unraveltao/Unravel/actions/workflows/unravel-toolchain.yml)
with `source` selected. For editing see [Zed setup](editors/zed/README.md)
and the [language server](editors/lsp/README.md).

## Reference compiler smoke test

Build the pinned AnTT toolchain following [AnTT's build instructions](antt/README.md). The stage-0 reference compiler supports a minimal core-only program:

```sh
cd antt
cargo build --locked --release -p antt
cd ..
JOBS=1 ./unravel stage0 --unproved examples/unravel-first/crates /tmp/unravel-first
/tmp/unravel-first
echo $?  # expected 42
```

The stage-0 path generates an executable using the existing reference frontend and backend. It checks the backend proof but does not verify the application's contracts, borrow checking, or typing guarantees. Use this as a smoke test only.

The complete compiler can be built using [the original bootstrap instructions](rattle/README.md#building-from-source). Run the resulting compiler through `./unravel`; the native CLI and Bazel root/module discovery accept `.u`. A fully verified build requires the verified build path and all original assumptions. Consult the [threat model](rattle/docs/THREAT_MODEL.md).

## Complete compiler and verification

The manual [Build and verify Unravel workflow](.github/workflows/unravel-toolchain.yml) is intended for the free x86-64 GitHub-hosted Linux runner on this public repository. The default `source` mode starts with the reference compiler in this repository. The optional `seed` mode verifies the SHA-256 of an independently reproduced upstream compiler from commit `3237c1496`, then uses the documented given-compiler bootstrap. Both modes require equal stage-4 and stage-5 compiler binaries and record which bootstrap mode produced the artifact. A separate verification job builds and executes the native `.u` example, rejects the deliberately false contract, and runs the module loader regression tests. The workflow uploads the built compiler, AnTT proof checker, source revision, SHA-256 manifest, license notices and logs.

When the complete compiler is available at `rattle/build/rattle` (the historical internal Bazel path) and `rattle/build/unravel`, the same acceptance checks can be run locally with the upstream-pinned Bazel version:

```sh
cd rattle
bazel test //examples/unravel_verified:unravel_verified_test
bazel build //examples/unravel_rejected:unravel_rejected  # expected failure on the false postcondition
bazel test //compiler/driver/tests:driver_tests_run
```

### Source bootstrap acceptance

The [source run on 2026-12-23 UTC](https://github.com/unraveltao/Unravel/actions/runs/51389030328)
passed for [82de9d5](https://github.com/unraveltao/Unravel/commit/82de9d52e0731ac7a6b312b94f10bed4879f6a2f)
on Linux x86-64. It built the first compiler with AnTT and skipped the
upstream executable download. A second runner checked the first compiler
and revision, then built stages 2 through 5. The stage 4 and 5 directories
matched byte for byte. The final compiler's SHA-256 was
`b10f8e73994594e533583f625048d922e3dd84b7969bcd74a06f2f71b6aff889`.

The [verification job](https://github.com/unraveltao/Unravel/actions/runs/51389030328/job/158989802311)
proved and ran the example returning 42. It rejected the false postcondition
`result ≡ 43` with the counterexample `result = 42`. The driver suite passed
all 66 tests. These checks cover the example and the module loader. The
compiler itself still depends on Rust, AnTT and a trusted reference front end.
See [bootstrap assumptions](rattle/bootstrap/README.md#what-is-trusted).

### Earlier runs and recovery

The [seed-bootstrap acceptance run (2026-12-23)](https://github.com/unraveltao/Unravel/actions/runs/51318003629) passed. Its stage-4 and stage-5 executables were byte-identical. The native `.u` positive example proved and returned 42, the false postcondition was rejected with the concrete result 42, and the driver suite reported 66 passing tests and zero failures. The generated compiler's SHA-256 was `1e043ff26772e3bce58ad1fcd8f8a0d5eccf6abdf8fb74f5d75545d0db9840ee`. This result used a prebuilt seed. The [earlier source run](https://github.com/unraveltao/Unravel/actions/runs/51315214158) completed stage 1 and stopped during stage 2 at the job time limit.

The manual workflow now builds stage 1 in a separate job. A fresh runner checks the revision and SHA-256 manifest of the first compiler from the same run, rebuilds the host tools and generated sources, then runs stages 2 through 5. If the second job fails, retry failed jobs within the seven-day checkpoint retention period. Otherwise start a new run. The checkpoint is executable code. Only resume from a trusted build of exactly the same revision. Local `./bootstrap.sh` still runs all stages by default.

The installed complete compiler also built the first two native source files locally, and the resulting executable returned 42. A cold local proof run on a 7.7 GiB WSL virtual machine with 2 GiB swap was interrupted when swap approached capacity during core-library proof checking. Use the cloud workflow for cold proof builds on memory-constrained machines.

From the repository root, with the built compiler installed:

```sh
./unravel build --unproved --threads 2 --crate-name app --output /tmp/unravel-full-first \
    --library-crates core core=rattle/library/core/src/lib.u app=examples/unravel-first/main.u,core
/tmp/unravel-full-first
echo $?  # observed 42
```

## Attribution

Unravel retains Rattle's Apache-2.0 license, third-party notices, and upstream code attribution. See [LICENSE](LICENSE), [NOTICE](NOTICE), and the component-specific notices.
