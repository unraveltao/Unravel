# Unravel

Experimental independent language fork based on Anthropic's Rattle research preview.

Unravel uses `.u` for native source code. Legacy `.rt` files remain supported for the upstream compiler, standard library, and proof ecosystem. Rust dialect files remain `.rs`. The upstream internal proof module names and artifact formats are retained in this initial migration.

## Build and execute the first example

Supported initial host: x86-64 Linux. On Windows, use WSL2.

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

The manual [Build and verify Unravel workflow](.github/workflows/unravel-toolchain.yml) is intended for the free x86-64 GitHub-hosted Linux runner on this public repository. The default `source` mode uses the original source bootstrap. The optional `seed` mode verifies the SHA-256 of an independently reproduced upstream compiler from commit `3237c1496`, then uses the documented given-compiler bootstrap. Both modes require equal stage-4 and stage-5 compiler binaries and record which bootstrap mode produced the artifact. A separate verification job builds and executes the native `.u` example, rejects the deliberately false contract, and runs the module loader regression tests. The workflow uploads the built compiler, AnTT proof checker, source revision, SHA-256 manifest, license notices and logs.

When the complete compiler is available at `rattle/build/rattle` (the historical internal Bazel path) and `rattle/build/unravel`, the same acceptance checks can be run locally with the upstream-pinned Bazel version:

```sh
cd rattle
bazel test //examples/unravel_verified:unravel_verified_test
bazel build //examples/unravel_rejected:unravel_rejected  # expected failure on the false postcondition
bazel test //compiler/driver/tests:driver_tests_run
```

The [seed-bootstrap acceptance run (2026-12-23)](https://github.com/unraveltao/Unravel/actions/runs/51318003629) passed. Its stage-4 and stage-5 executables were byte-identical. The native `.u` positive example proved and returned 42, the false postcondition was rejected with the concrete result 42, and the driver suite reported 66 passing tests and zero failures. The generated compiler's SHA-256 was `1e043ff26772e3bce58ad1fcd8f8a0d5eccf6abdf8fb74f5d75545d0db9840ee`. This is the given-compiler bootstrap result; the independent full-source bootstrap is tracked by [the source-mode run](https://github.com/unraveltao/Unravel/actions/runs/51315214158).

The installed complete compiler also built the first two native source files locally, and the resulting executable returned 42. A cold local proof run on a 7.7 GiB WSL virtual machine with 2 GiB swap was interrupted when swap approached capacity during core-library proof checking. Use the cloud workflow for cold proof builds on memory-constrained machines.

From the repository root, with the built compiler installed:

```sh
./unravel build --unproved --threads 2 --crate-name app --output /tmp/unravel-full-first \
    --library-crates core core=rattle/library/core/src/lib.rt app=examples/unravel-first/main.u,core
/tmp/unravel-full-first
echo $?  # observed 42
```

## Attribution

The fork retains Rattle's Apache-2.0 license, third-party notices, and upstream code attribution. See [LICENSE](LICENSE), [NOTICE](NOTICE), and the component-specific notices.

## Initial acceptance (2026-12-23)

On x86-64 Ubuntu under WSL2, the initial Unravel source changes were tested in a native Linux build copy and matched to the E-drive project by SHA-256. The pinned AnTT release build succeeded. The reference compiler compiled both `main.u` and `math.u` into a 106,496-byte ELF64 x86-64 program. The compiler exited with 0, and two executions (including the copied executable in the E-drive project) exited with 42, the expected result.

The source-discovery and duplicate-module checks passed. The backend proof check admitted 7 declarations with zero rejections or holes. Stage 0 skipped 101 unsupported core-library items, zero application items, and reported zero uncompiled functions. This smoke test uses `--unproved`; the application's contracts, full compiler self-hosting, and added full-driver regression tests have not been verified.

Local evidence is retained under `rattle/build/unravel-smoke/`, including the binary, machine-readable acceptance record, compilation log, and backend proof log. From the repository root under WSL:

```sh
./rattle/build/unravel-smoke/first
echo $?  # observed 42
```
