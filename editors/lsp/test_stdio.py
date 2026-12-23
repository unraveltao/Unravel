#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""End-to-end stdio test against the installed compiler. Run under WSL."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
URI = "file:///E:/sample%20project/main.u"


def send(method, params, request=None):
    message = {"jsonrpc": "2.0", "method": method, "params": params}
    if request is not None:
        message["id"] = request
    body = json.dumps(message, ensure_ascii=False).encode()
    server.stdin.write(f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
    server.stdin.flush()


def receive():
    header = server.stdout.readline()
    assert header.startswith(b"Content-Length:"), header
    assert server.stdout.readline() == b"\r\n"
    return json.loads(server.stdout.read(int(header.split(b":")[1])))


def ask(method, row, col):
    send("textDocument/" + method, {"textDocument": {"uri": URI},
         "position": {"line": row, "character": col}}, 2)
    reply = receive()
    assert reply.get("id") == 2, reply
    return reply["result"]


def change(text, version):
    send("textDocument/didChange", {"textDocument": {"uri": URI, "version": version},
                                   "contentChanges": [{"text": text}]})


def errors(version):
    event = receive()
    assert event["method"] == "textDocument/publishDiagnostics", event
    p = event["params"]
    assert (p["uri"], p["version"]) == (URI, version), p
    return p["diagnostics"]


def module_test():
    global URI
    # Use the real two-file example, without writing to either source file.
    root = ROOT / "examples/unravel-first"
    URI = (root / "main.u").as_uri()
    other = (root / "math.u").as_uri()
    source = 'mod math;\nfn main() -> u8 {\n    let value = math::answer();\n    value\n}'
    send("textDocument/didOpen", {"textDocument": {"uri": URI, "text": source,
         "languageId": "unravel", "version": 1}})
    pos = source.splitlines()[2].index("answer") + 2
    names = ask("completion", 2, pos)
    assert [i["label"] for i in names] == ["answer"], names
    assert ask("definition", 2, pos)["uri"] == other
    assert "u8" in ask("hover", 3, 7)["contents"]["value"]
    assert "u8" in ask("hover", 2, 10)["contents"]["value"]
    assert not errors(1)
    edited = 'pub fn answer() -> bool { true }\nfn hidden() {}'
    send("textDocument/didOpen", {"textDocument": {"uri": other, "text": edited,
         "languageId": "unravel", "version": 1}})
    assert "bool" in ask("hover", 3, 7)["contents"]["value"]
    assert [i["label"] for i in ask("completion", 2, pos - 2)] == ["answer"]
    reports = {event["params"]["uri"]: event["params"]["diagnostics"]
               for event in (receive(), receive())}
    assert not reports[other] and "bool" in reports[URI][0]["message"], reports
    send("textDocument/didClose", {"textDocument": {"uri": other}})
    assert receive()["params"]["uri"] == other
    assert not errors(1)
    assert "u8" in ask("hover", 3, 7)["contents"]["value"]
    change('mod math;\nuse math::answer;\nfn main() -> u8 { let v = answer(); v }', 2)
    assert ask("definition", 2, 27)["uri"] == other
    assert "u8" in ask("hover", 2, 37)["contents"]["value"]
    assert not errors(2)
    send("textDocument/didClose", {"textDocument": {"uri": URI}})
    assert not errors(2)
    print("Passed: module exports, imports, definition URI, inferred return type, live dependency changes and disk fallback")


def proof_test(binary):
    # Preserve the inputs next to the other ignored Zed build artifacts.
    import tempfile
    parent = ROOT / "rattle/build/zed-unravel"
    parent.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="proof-test-", dir=parent))
    source = folder / "demo file.u"
    package = folder / "package"

    def prepare(target, success):
        result = subprocess.run([binary, "--proof-package", source, target],
                                capture_output=True, timeout=5)
        assert (result.returncode == 0) == success, (target, result.stderr)

    source.write_text("mod math;\nfn main() -> u8 { math::answer() }\n")
    (folder / "BUILD.bazel").write_text('fail("ignore user build rules")')
    prepare(package, False)
    assert not package.exists()
    module = folder / "math.u"
    module.write_text("pub fn answer() -> u8 { 42 }\n")
    prepare(package, True)
    assert (package / "src/main.u").read_bytes() == source.read_bytes()
    assert (package / "src/math.u").read_bytes() == module.read_bytes()
    assert b"auto as default_tactic" in (package / "proofs/Lib.antt").read_bytes()
    assert "rattle_binary(name" in (package / "BUILD.bazel").read_text()
    module.write_text("pub fn answer() -> u8 { 43 }\n")
    prepare(package, False)
    assert b"42" in (package / "src/math.u").read_bytes()
    (folder / "math.rs").write_text("pub fn answer() -> u8 { 44 }\n")
    prepare(folder / "ambiguous", False)
    source.write_text("mod __root;\nfn main() {}")
    prepare(folder / "reserved", False)
    print("Passed: saved proof inputs, fixed build rule, no overwrite, missing and ambiguous modules")


def test():
    send("initialize", {"capabilities": {}}, 1)
    assert receive()["result"]["capabilities"]["textDocumentSync"] == 1
    send("initialized", {})
    source = 'fn answer() -> u8 { 42 }\nfn main() -> u8 { answer() }'
    send("textDocument/didOpen", {"textDocument": {"uri": URI, "text": source,
         "languageId": "unravel", "version": 1}})
    assert not errors(1)
    assert "fn answer()" in ask("hover", 1, 20)["contents"]["value"]
    assert ask("definition", 1, 20)["range"]["start"] == {"line": 0, "character": 3}
    assert "answer" in [v["label"] for v in ask("completion", 1, 20)]
    local = 'fn greet(count: u8) { let local = count; pri }'
    change(local, 2)
    prefix = local.index("pri")
    names = [v["label"] for v in ask("completion", 0, prefix)]
    assert "local" in names and "count" in names, names
    assert [v["label"] for v in ask("completion", 0, prefix + 3)] == ["println!"]
    change('fn main() { let = ; }', 3)
    change('fn main() { let s = "你好🌍"; let x: u8 = false; }', 4)
    issue, = errors(4)
    assert "bool" in issue["message"] and issue["range"] == {
        "start": {"line": 0, "character": 40}, "end": {"line": 0, "character": 45}}, issue
    change('fn main() { let age: u8 = 300; let flag: bool = 42; }', 5)
    first, second = errors(5)
    assert "u8" in first["message"] and "bool" in second["message"]
    change('fn main() { let = ; }', 6)
    assert "pattern" in errors(6)[0]["message"]
    change(source, 7)
    assert not errors(7)
    change('// fn old() {}\nfn hello() { let other = 1; }\nfn main() { }', 8)
    names = [v["label"] for v in ask("completion", 2, 12)]
    assert "hello" in names and "other" not in names and "old" not in names, names
    assert not ask("completion", 0, 6)
    send("textDocument/didClose", {"textDocument": {"uri": URI}})
    assert not errors(8)
    module_test()
    send("shutdown", None, 3)
    assert receive()["result"] is None
    send("exit", None)
    assert server.wait(timeout=5) == 0
    print("Passed: stdio lifecycle, hover, definition, completion, coalescing, UTF-16, compiler errors and clearing")


if __name__ == "__main__":
    binary = sys.argv[1] if len(sys.argv) > 1 else ROOT / "rattle/build/unravel-lsp"
    proof_test(binary)
    with subprocess.Popen([binary, ROOT], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as server:
        try:
            test()
        finally:
            server.stdin.close()
