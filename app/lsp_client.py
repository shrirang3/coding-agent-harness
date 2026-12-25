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
