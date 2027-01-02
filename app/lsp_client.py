"""A small Language Server Protocol client over stdio.

Starts the server named by LSP_COMMAND (for example "pyright-langserver --stdio")
and speaks JSON-RPC to it with Content-Length framing.
"""

import atexit
import json
import os
import pathlib
import shlex
import subprocess
import threading
import time
import urllib.parse

# How long to wait for diagnostics after a document changed. Servers publish them
# whenever they are ready, so this trades latency for catching errors immediately.
DIAGNOSTICS_WAIT_SECONDS = float(os.getenv("LSP_DIAGNOSTICS_WAIT", "5"))


class LSPClient:
    # Add extensions here when you point LSP_COMMAND at another language's server.
    extension_to_language = {".py": "python", ".pyi": "python"}

    @classmethod
    def from_environment(cls):
        command = os.getenv("LSP_COMMAND")
        return cls(shlex.split(command)) if command else None

    def __init__(self, command):
        self.process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
        )
        atexit.register(self.process.kill)
        self.changed = threading.Condition()
        self.write_lock = threading.Lock()
        self.responses = {}
        self.received = []  # every notification, in order; a cursor is an index into it
        self.awaiting = {}  # uri -> number of notifications seen when it last changed
        self.next_id = 0
        self.closed = False
        threading.Thread(target=self._read_forever, daemon=True).start()

        root = pathlib.Path.cwd().as_uri()
        self.request("initialize", {
            "processId": os.getpid(),
            "rootUri": root,
            "workspaceFolders": [{"uri": root, "name": "workspace"}],
            "capabilities": {
                "textDocument": {
                    "definition": {},
                    "references": {},
                    "publishDiagnostics": {"versionSupport": True},
                }
            },
        }, timeout=30)
        self.notify("initialized", {})

    def _send(self, message):
        body = json.dumps({"jsonrpc": "2.0", **message}).encode()
        with self.write_lock:
            self.process.stdin.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
            self.process.stdin.flush()

    def _read_message(self):
        length = None
        while line := self.process.stdout.readline():
            if not line.strip():
                return json.loads(self.process.stdout.read(length))
            name, _, value = line.decode().partition(":")
            if name.lower() == "content-length":
                length = int(value)
        return None

    def _read_forever(self):
        try:
            while message := self._read_message():
                if "method" in message and "id" in message:
                    self._answer(message)
                    continue
                with self.changed:
                    if "method" in message:
                        self.received.append(message)
                    else:
                        self.responses[message["id"]] = message
                    self.changed.notify_all()
        except (OSError, ValueError, TypeError):
            pass  # a broken stream is handled like a closed one
        with self.changed:
            self.closed = True
            self.changed.notify_all()

    def _answer(self, message):
        # Servers may ask the client for settings. We have none: null means "use defaults".
        result = None
        if message["method"] == "workspace/configuration":
            result = [None] * len(message["params"]["items"])
        self._send({"id": message["id"], "result": result})

    def request(self, method, params, timeout=10):
        with self.changed:
            self.next_id += 1
            request_id = self.next_id
        self._send({"id": request_id, "method": method, "params": params})
        with self.changed:
            self.changed.wait_for(lambda: request_id in self.responses or self.closed, timeout)
            response = self.responses.pop(request_id, None)
        if response is None:
            raise RuntimeError(f"language server did not answer {method}")
        if "error" in response:
            raise RuntimeError(response["error"]["message"])
        return response.get("result")

    def notify(self, method, params):
        if method in ("textDocument/didOpen", "textDocument/didChange"):
            with self.changed:
                self.awaiting[params["textDocument"]["uri"]] = len(self.received)
        self._send({"method": method, "params": params})

    def _has_diagnostics(self, uri, since):
        return any(
            n["method"] == "textDocument/publishDiagnostics" and n["params"]["uri"] == uri
            for n in self.received[since:]
        )

    def notifications(self, after=0, timeout_ms=0):
        """Return notifications past the cursor, first waiting for changed files' diagnostics."""
        deadline = time.monotonic() + max(timeout_ms / 1000, DIAGNOSTICS_WAIT_SECONDS)
        with self.changed:
            for uri, since in self.awaiting.items():
                self.changed.wait_for(
                    lambda: self.closed or self._has_diagnostics(uri, since),
                    max(0, deadline - time.monotonic()),
                )
            self.awaiting.clear()
            return {"cursor": len(self.received), "notifications": self.received[after:]}


DOC_VERSIONS ={}
DIAG_CURSOR=0
SHOWN_DIAGS={}

def lsp_open(lsp_client, file_path):
    path=os.path.abspath(file_path)
    uri=pathlib.Path(path).as_uri()

    if uri not in DOC_VERSIONS:
        with open(path) as f:
            text=f.read()
            lsp_client.notify("textDocument/didOpen",{
            "textDocument": {
            "uri": uri,
            "languageId": lsp_client.extension_to_language.get(os.path.splitext(path)[1]),
            "version": 1,
            "text": text
            }
        })
        DOC_VERSIONS[uri] = 1
    return uri

def lsp_sync_write(lsp_client, file_path, text):
    uri=pathlib.Path(os.path.abspath(file_path)).as_uri()
    if uri in DOC_VERSIONS:
        DOC_VERSIONS[uri] += 1
        lsp_client.notify("textDocument/didChange", {
            "textDocument": {
                "uri": uri,
                "version": DOC_VERSIONS[uri]
            },
            "contentChanges" : [
                {
                    "text": text
                }
            ]
        })
    else:
        lsp_open(lsp_client, file_path)

def lsp_go_to_definition(lsp_client, args):
    uri=lsp_open(lsp_client, args["filePath"])
    result=lsp_client.request("textDocument/definition",{
        "textDocument": {"uri": uri},
        "position": {"line": args["line"]-1, "character": args["character"]-1}
    })

    if isinstance(result, dict) and "result" in result:
        result=result["result"]
    if not result:
        return "No definition found."
    if isinstance(result, list):
        result=result[0]


    def_path = urllib.parse.unquote(urllib.parse.urlparse(result["uri"]).path)
    start = result["range"]["start"]
    return f"Defined in {os.path.relpath(def_path)}:{start['line'] + 1}:{start['character'] + 1}"

def lsp_find_references(lsp_client, args):
    uri=lsp_open(lsp_client, args["filePath"])
    result=lsp_client.request("textDocument/references",{
        "textDocument": {"uri": uri},
        "position": {"line": args["line"]-1, "character": args["character"]-1},
        "context": {"includeDeclaration": True}
    })

    if isinstance(result, dict) and "result" in result:
        result=result["result"]
    if not result:
        return "No references found"

    by_file={}
    for loc in result:
        file_path = os.path.relpath(urllib.parse.unquote(urllib.parse.urlparse(loc["uri"]).path))
        start = loc["range"]["start"]
        by_file.setdefault(file_path, []).append(f"  Line {start['line'] + 1}:{start['character'] + 1}")
    out=[f"Found {len(result)} references across {len(by_file)} files:"]
    for path, lines in by_file.items():
        out += ["", f"{path}:"] + lines
    return "\n".join(out)

def lsp_poll_diagnostics(lsp_client):
    global DIAG_CURSOR
    r=lsp_client.notifications(after=DIAG_CURSOR, timeout_ms=0)
    DIAG_CURSOR=r["cursor"]

    #keeping latest cuurent report per file
    latest={}
    for n in r["notifications"]:
        if n.get("method")!="textDocument/publishDiagnostics":
            continue
        p=n["params"]
        version=p.get("version")
        if version is not None and version != DOC_VERSIONS.get(p["uri"]):
            continue
        latest[p["uri"]]=p["diagnostics"]

    #diff each files report against what the model already saw
    new={}
    for uri, diags in latest.items():
        current=set()
        for d in diags:
            s=d["range"]["start"]
            current.add((s["line"]+1, s["character"]+1, d["message"]))
        fresh = current - SHOWN_DIAGS.get(uri, set())
        SHOWN_DIAGS[uri] = current
        if fresh:
            path=os.path.relpath(urllib.parse.unquote(urllib.parse.urlparse(uri).path))
            new[path]=sorted(fresh)

    # format
    if not new:
        return ""
    out=["<new-diagnostics>The following new diagnostic issues were detected:"]

    for path, issues in new.items():
        out+=["", f"{path}:"] + [f"  [Line {l}:{c}] {m}" for l, c, m in issues]

    return "\n".join(out) + "</new-diagnostics>"
