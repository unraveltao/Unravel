# Bootstrapping Unravel

<!-- Modified for Unravel. The original Rattle stage names remain in build paths. -->

The [source bootstrap](../../UNRAVEL.md#build-the-complete-compiler-from-source)
uses AnTT to compile the first stage without a prebuilt Rattle or Unravel
executable. The compiler can then compile its own source. The separate
native-source check below exercises the migration to `.u`.

## Native source migration

Compiler and library modules under `src/` now use `.u`, including their test crates.
Some links still point at original third-party files outside these trees.
Legacy programs, fixtures and the external sources retain their original names.
Bazel and the bootstrap generate `.u` for the assembly listings,
logic hashes and compiler source hash.

Migrate only one copy of each module. The loader rejects a `.u` file
beside a competing `.rt`, `.rs` or `mod.rs` source. The optional
given-compiler bootstrap makes a private `.rt` view under
`build/stage1/seed-inputs` for older compilers. Stage 2 and later read
the real source paths. Source mode starts with AnTT and skips this view.

## Check the small compiler with native sources

From a trusted Git checkout on Linux, with the full compiler installed at
`rattle/build/unravel` and AnTT at `antt/target/release/antt`, run

```sh
bash rattle/bootstrap/native-check.sh
```

Set `ANTT` to select another trusted AnTT binary. Use a Linux filesystem
for `TMPDIR` with room for the snapshot and both builds. The script keeps
the directory it prints, including the revision, crate list and both binaries.
It checks the exact archived paths of HEAD and fails on any remaining
`.rt` entry under compiler or library `src/` directories. To test a different
revision or Git tree, pass its ID as the last argument. Edits outside the chosen tree are
excluded. The check requires every crate root in the snapshot to use `.u`,
including generated roots. It never renames files in your checkout.

The installed compiler builds the small bootstrap CLI. That CLI rebuilds
itself serially from the same inputs. The check compares the two executables
byte for byte. The second CLI then compiles the two-file example and checks
that its executable returns 42. This tests native module loading and reproducibility for
the small compiler. It still requires a seed and excludes the full optimizer,
AnTT integration and compiler correctness proofs.

### First native-source result

On 2026-12-23, a Linux x86-64 run against revision
[`2ceae3b15`](https://github.com/unraveltao/Unravel/commit/2ceae3b157d7e0a33c7eb61496cc196706217829)
used the compiler and AnTT from the [seed build](https://github.com/unraveltao/Unravel/actions/runs/51318003629).
The archive contained 74 native crate roots and two generated legacy roots
in the small compiler's dependency graph. Both bootstrap executables had
SHA-256 `cfa178aad08d37947d946f0b75f125325367e6f17d7db4a9c2406ddc0cdc512c`.
The second one built [the example](../../examples/unravel-first/main.u),
which returned 42. This is a historical result. The hash can change as
the source tree, filenames or toolchain change.

## Build the full development compiler from native sources

```sh
bash rattle/bootstrap/native-check.sh --full
```

This mode builds the complete CLI once with the installed Unravel compiler.
It uses one job, baseline code generation and a Rust runtime with LTO off.
The snapshot uses the pinned Rust toolchain and requires the
`x86_64-unknown-linux-musl` target and cached Cargo dependencies. To fetch
them first, run `(cd antt && rustup target add x86_64-unknown-linux-musl && cargo fetch --locked)`.
The new executable stays in the printed workspace at `rattle/build/unravel`.
The script runs a Hello World smoke test with the snapshot's native library
sources and `--unproved`. For the release comparison, use the source
bootstrap below. The native checks leave the installed compiler in place.

To test whether the full development compiler reproduces itself, run

```sh
bash rattle/bootstrap/native-check.sh --full-rebuild
```

The installed compiler builds the small CLI. That CLI builds the full
development compiler, which then compiles its own sources again. The script
checks the generated AnTT shims and imports before reusing the Rust image.
It compares the complete stage directories byte for byte, including the
interfaces, object files and executables, then runs Hello World with the
second compiler. This checks baseline self-hosting with a seed. It does not
replace the source bootstrap or the optimized stage 4 and 5 comparison.

Keep the optimized compiler for the editor. A baseline development build
can exceed the 15-second limit for live diagnostics, especially on a cold
standard library build. The editor also accepts an older pinned toolchain
whose library roots still use `.rt`.

### Full baseline self-rebuild (2026-12-24)

On Linux x86-64 the local `--full-rebuild` check used [the migrated
sources](https://github.com/unraveltao/Unravel/commit/82de9d52e0731ac7a6b312b94f10bed4879f6a2f)
and the installed [seed](https://github.com/unraveltao/Unravel/actions/runs/51318003629).
The small CLI used 76 native roots. Both full compilations used 209 native
roots and produced identical directories (632 files each). Both executables
had SHA-256 `e007fa5a22a2c19af17f56c2538574a1f257a889a37e3717aa6e77254ba001ae`.
The rebuilt compiler compiled Hello World successfully with `--unproved`.

### Development build check (2026-12-23)

With the installed Unravel seed from the [seed build](https://github.com/unraveltao/Unravel/actions/runs/51318003629),
the two small builds each used 76 native roots and produced identical
executables (SHA-256 `c8a75bb10328bd6f5e9f6bf8086518ccb5248d1dc708d7837f3856674b9232f9`).
The example returned 42.

The full CLI was also built from 209 native roots in a Linux x86-64
snapshot. The steps were run individually, reusing the Rust image after
matching the generated shims and imports against a mixed-source build.
This CLI compiled the native standard library and the Hello World example.
The program printed `Hello, world!`. The mixed-source CLI built a two-file
program that returned 42. Both runs used `--unproved`. These checks cover
module loading, compilation and execution. They do not establish a
seedless bootstrap, release-stage equality or a proof of the executables.

## Checking the first compiler in CI

Run `bash rattle/bootstrap/test-checkpoint.sh` from the repository root on Linux.
The test exercises packaging, the downloaded file permissions and failure
diagnostics without running the compiler. It prints its temporary directory.

The manual workflow writes the first compiler, its commit and a two-file
manifest to a run artifact. The next job receives the manifest digest separately
through the first job's outputs. It checks the digest, both files and the revision
before installing the compiler. A matching digest does not establish that the
compiler itself is trustworthy.

If a check fails, inspect the first job's artifact and logs. A missing digest
or manifest mismatch indicates a problem with the job outputs or artifact.
A file mismatch means the payload differs from the manifest. A revision
mismatch means the jobs used different commits. Use a new source run for a
different revision. Never replace a failed check with an unverified binary.

## Stages

`bootstrap.sh` runs a fixed schedule, similar to rustc's.

| Stage | Built by | Result |
|---|---|---|
| 0 | Cargo | AnTT |
| 1 | AnTT | A slow compiler without the prover |
| 2 | Stage 1 | The full compiler |
| 3 | Stage 2 | A dev build, which is fast enough to run O3 |
| 4 | Stage 3 | An O3 build |
| 5 | Stage 4 | Another O3 build, which must match stage 4 byte for byte |

For stage 1, AnTT runs a small Rattle compiler that is itself written in AnTT. [The reference front end](../reference/README.md) lowers source to MIR, and a simple backend in `backend/` turns that MIR into an executable. This backend is verified against [the same theorem](../compiler/backend/refinement/README.md) as the main compiler, and AnTT checks its proof directly. That theorem assumes that the reference's MIR never faults, which we don't prove.

## Rechecking proofs

The Unravel executable (`rattle` internally) normally checks proofs itself, so a buggy compiler could accept a bad proof. For a program without `async`, assembly, or foreign code, you can instead [recheck its proofs](recheck/README.md) with AnTT alone and then compile it with the bootstrap backend.

## What is trusted

- AnTT and the Rust toolchain that builds it.
- The reference front end, which is not verified.
- The semantics of MIR and the model of x86 and Linux.
- The shell scripts that drive the build.

The final `unravel` executable is not verified, since it statically links AnTT (written in Rust) and `bootstrap.sh` builds it without checking proofs. [BACKEND.md](BACKEND.md) has the precise theorem, the full trusted base and the backend's design.
