# SPDX-License-Identifier: Apache-2.0
"""Expose only the editor's selected source buffers as anonymous, read-only files."""
import json
import os
import re
import sys

argv = ["/usr/bin/bwrap", "--die-with-parent", "--unshare-all", "--clearenv",
        "--ro-bind", "rattle/build/unravel", "/compiler",
        "--ro-bind", "rattle/library", "/rattle/library",
        "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", "--dir", "/src"]
for name, text in json.load(sys.stdin).items():
    if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name):
        raise ValueError("invalid module name")
    fd = os.memfd_create(name)
    with os.fdopen(fd, "wb", closefd=False) as source:
        source.write(text.encode("utf-8"))
    os.lseek(fd, 0, os.SEEK_SET)
    os.set_inheritable(fd, True)
    argv.extend(["--ro-bind-data", str(fd), f"/src/{name}.u"])
argv.extend(["/compiler", "build", "--unproved", "--threads", "2",
             "--crate-name", "app", "--output", "/tmp/check",
             *sys.argv[1:], "app=/src/__root.u,core,std"])
os.execv(argv[0], argv)
