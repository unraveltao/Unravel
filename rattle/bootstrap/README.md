# Bootstrapping Unravel

<!-- Modified for Unravel. The original Rattle stage names remain in build paths. -->

The [source bootstrap](../../UNRAVEL.md#build-the-complete-compiler-from-source)
uses AnTT to compile the first stage without a prebuilt Rattle or Unravel
executable. The compiler can then compile its own source. The separate
native-source check below exercises the migration to `.u`.

## Check the small compiler with native sources

From a trusted Git checkout on Linux, with the full compiler installed at
`rattle/build/unravel` and AnTT at `antt/target/release/antt`, run

```sh
bash rattle/bootstrap/native-check.sh
```

Set `ANTT` to select another trusted AnTT binary. Use a Linux filesystem
for `TMPDIR` with room for the snapshot and both builds. The script keeps
the directory it prints, including the revision, crate list and both binaries.
It uses GNU tar to convert tracked `.rt` paths under `src/` and their symlink
targets in an isolated archive of HEAD. Uncommitted source edits are excluded.
The generated assembly table and compiler source hash still use `.rt`.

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
