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
    send("shutdown", None, 3)
    assert receive()["result"] is None
    send("exit", None)
    assert server.wait(timeout=5) == 0
    print("Passed: stdio lifecycle, hover, definition, completion, coalescing, UTF-16, compiler errors and clearing")


if __name__ == "__main__":
    binary = sys.argv[1] if len(sys.argv) > 1 else ROOT / "rattle/build/unravel-lsp"
    with subprocess.Popen([binary, ROOT], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as server:
        try:
            test()
        finally:
            server.stdin.close()
