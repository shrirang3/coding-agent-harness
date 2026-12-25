"""A toy language server: finds `def NAME`, and reports any line containing BAD."""

import json
import re
import sys

docs = {}


def send(message):
    body = json.dumps({"jsonrpc": "2.0", **message}).encode()
    sys.stdout.buffer.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
    sys.stdout.buffer.flush()


def location(uri, line, start, end):
    return {"uri": uri, "range": {"start": {"line": line, "character": start}, "end": {"line": line, "character": end}}}


def find(pattern):
    return [location(uri, i, m.start(1), m.end(1)) for uri, text in docs.items()
            for i, line in enumerate(text.splitlines()) for m in re.finditer(pattern, line)]


def handle(method, params):
    if method in ("textDocument/didOpen", "textDocument/didChange"):
        doc = params["textDocument"]
        docs[doc["uri"]] = doc["text"] if "text" in doc else params["contentChanges"][0]["text"]
        send({"method": "textDocument/publishDiagnostics", "params": {
            "uri": doc["uri"], "version": doc["version"],
            "diagnostics": [{**location("", i, 0, 1), "message": "BAD is not defined"}
                            for i, line in enumerate(docs[doc["uri"]].splitlines()) if "BAD" in line],
        }})
    if method in ("textDocument/definition", "textDocument/references"):
        line = docs[params["textDocument"]["uri"]].splitlines()[params["position"]["line"]]
        column = params["position"]["character"]
        word = next(m[0] for m in re.finditer(r"\w+", line) if m.start() <= column < m.end())
        return find(rf"def ({word})\b" if method.endswith("definition") else rf"\b({word})\b")
    return {"capabilities": {}} if method == "initialize" else None


while header := sys.stdin.buffer.readline():
    sys.stdin.buffer.readline()
    message = json.loads(sys.stdin.buffer.read(int(header.split(b":")[1])))
    if "method" not in message:
        continue
    result = handle(message["method"], message.get("params"))
    if message["method"] == "initialized":
        send({"id": "settings", "method": "workspace/configuration", "params": {"items": [{}]}})
    if "id" in message:
        send({"id": message["id"], "result": result})
