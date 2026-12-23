# Hello, world!

Open `main.u` in Windows Zed with the [Unravel extension](../../editors/zed/README.md).
The status bar should say **Unravel**. Click the triangle next to `fn main()` to
save the current file and run it. The terminal should print `Hello, world!`.

Without the extension, run `wsl.exe -d Ubuntu --exec bash run.sh` from this folder
on Windows, or `bash run.sh` on x86-64 Linux. The existing project task
`Unravel: Run Hello World (WSL)` runs this example only.

Both routes use the [full compiler](../../UNRAVEL.md) with `--unproved`.
The proof warning is expected. Only run trusted source.
