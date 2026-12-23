# Unravel for Zed

Local Windows package tested with Zed 1.33 and WSL Ubuntu on x86-64 Linux.
Open a saved `.u` file and look for **Unravel** in the status bar. Click ▶ next
to a top-level `fn main()`. Zed saves the active file and displays program
output or compiler diagnostics in its terminal. Save other modules separately.
The runner preserves the program's exit code, so a program returning 42 will
show a nonzero task status. The example in `examples/hello-world` returns 0.

The extension registers a dedicated structural Tree-sitter grammar, highlighting
(including contracts), outline, indentation and a tagged language task. The
[Unravel language server](../lsp/README.md) supplies local suggestions, hover,
definition lookup and live diagnostics. Type part of a function name and use
Tab to accept a suggestion. If an already-open project has no diagnostics
after an extension update, reopen it or use Zed's restart language server action.
The task runs trusted local programs with `--unproved`, core and std. File paths
must be accessible to Ubuntu and cannot contain commas, a compiler delimiter.
The task uses WSLENV for the source path and executes in the source's directory.
Only one program can run at a time per toolchain. A compile error stops execution.

## Verify a contract

Save all modules first. The triangle beside `fn main` runs the program.
Two tasks are registered for `ensures` on a top-level main function. You can
also search for Unravel in the Zed task picker.

- **Check contracts (trial)** checks the application's proof goals against
  the contracts of its dependencies. It uses the compiler's `.dev` target
  and the optional Linux toolchain below. It skips linking the proofs, checking
  static initializers and producing an executable verdict.
- **Verify executable (full build)** requests the complete Bazel build including
  the dependency proofs and the verdict. Both tasks run locally with one
  Bazel job. Neither runs your program or starts GitHub Actions.

The [positive example](../../rattle/examples/unravel_verified/src/main.u)
and [deliberately false contract](../../rattle/examples/unravel_rejected/src/main.u)
use their own Bazel targets for full builds. For trials and for full builds
of other trusted core-only programs, the server
copies the entry point as `src/main.u` and its direct sibling modules into a new
ignored `rattle/build/zed-unravel/proof-*/package` folder. It writes a fixed
build rule and the same automatic proof tactic as the positive example.
It does not import project build scripts or custom proof files. The copies
remain on disk for inspection. The [module limits](../lsp/README.md#scope)
apply. Avoid a sibling named `main.u`, nested modules and std dependencies.

Run skips proofs. Verify can fail because of build errors or resource limits.
Check the reported proof goal before concluding that a contract is false.

Install the [proof prerequisites](../../rattle/README.md#getting-started)
before using Verify. Cold builds can exceed a small WSL VM's memory even
at one job. Use trials during development on a small machine. The manual
CI workflow covers the two proof examples. To check a saved program from
the checkout root under WSL, use

```sh
ZED_FILE="$PWD/rattle/examples/unravel_verified/src/main.u" bash editors/zed/verify.sh --trial
```

Use `--query` to check only the label or `--plan` to inspect the full build
actions without proving anything. Omit the flag to run the full proof build.
Run `bash editors/zed/test-trial.sh` for the positive and negative trial tests.

## Build and install

1. Install the [complete compiler](../../UNRAVEL.md) for this checkout.
2. In WSL Ubuntu install a C compiler, put the Tree-sitter CLI (tested with
   0.27.3) on PATH and set `WASI_SDK_PATH` to the extracted WASI SDK (tested with 34).
   From the repository root run `bash editors/zed/build.sh`. This generates the
   parser, checks example parses, query syntax and entry-point detection, then
   compiles `rattle/build/zed-unravel/unravel.wasm`.
3. Follow the [server setup](../lsp/README.md) and run `bash editors/lsp/build.sh` in WSL.
4. In Windows PowerShell from the same checkout run `./editors/zed/install.ps1`.
   This copies the local prebuilt package into Zed's per-user extension folder.
   It refuses to overwrite an existing install. The language task references
   this checkout's `editors/zed` directory. Keep it in place. Reopen the file if
   necessary. Remove any project or user-level Rust association for `.u`.

The package is local and unpublished. To replace it, back up the installed folder
and use Zed's extension manager to uninstall the previous version before reinstalling.
The local installer bundles the generated parser rather than fetching a grammar repository.

## Optional Linux toolchain

For faster reads on WSL, put one absolute Linux path followed by a newline in
`rattle/build/zed-unravel/toolchain-root`. This must be a trusted checkout with
the matching full compiler and standard library. Only the toolchain and build
output move there. The active source file and its modules stay in their original
location. Refresh this checkout after toolchain changes. With no local override
the runner uses the checkout containing this script.
