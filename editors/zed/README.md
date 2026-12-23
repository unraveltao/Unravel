# Unravel for Zed

Local Windows package tested with Zed 1.33 and WSL Ubuntu on x86-64 Linux.
Open a saved `.u` file and look for **Unravel** in the status bar. Click ▶ next
to a top-level `fn main()`. Zed saves the active file and displays program
output or compiler diagnostics in its terminal. Save other modules separately.
The runner preserves the program's exit code, so a program returning 42 will
show a nonzero task status. The example in `examples/hello-world` returns 0.

The extension registers a dedicated structural Tree-sitter grammar, highlighting
(including contracts), outline, indentation and a tagged language task. It
doesn't provide a language server, full syntax validation or proof checking.
The task runs trusted local programs with `--unproved`, core and std. File paths
must be accessible to Ubuntu and cannot contain commas, a compiler delimiter.
The task uses WSLENV for the source path and executes in the source's directory.
Only one program can run at a time per toolchain. A compile error stops execution.

## Build and install

1. Install the [complete compiler](../../UNRAVEL.md) for this checkout.
2. In WSL Ubuntu install a C compiler, put the Tree-sitter CLI (tested with
   0.27.3) on PATH and set `WASI_SDK_PATH` to the extracted WASI SDK (tested with 34).
   From the repository root run `bash editors/zed/build.sh`. This generates the
   parser, checks example parses, query syntax and entry-point detection, then
   compiles `rattle/build/zed-unravel/unravel.wasm`.
3. In Windows PowerShell from the same checkout run `./editors/zed/install.ps1`.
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
