"""Test rig: a scripted, OpenAI-compatible LLM on localhost, and a way to run the agent.

No test here uses the network or a real model, so every run is free and repeatable.
"""

import itertools
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parent.parent
API_KEY = "sk-test-secret-key"
_ids = itertools.count(1)


def say(text, tokens=10):
    """The model answers with text."""
    return {"message": {"role": "assistant", "content": text}, "tokens": tokens}


def call(*calls, tokens=10):
    """The model calls tools: call(("bash", {"command": "ls"}), ...)."""
    tool_calls = [{
        "id": f"call_{next(_ids)}",
        "type": "function",
        "function": {"name": name, "arguments": args if isinstance(args, str) else json.dumps(args)},
    } for name, args in calls]
    return {"message": {"role": "assistant", "content": None, "tool_calls": tool_calls}, "tokens": tokens}


def fail(status):
    """The API answers with an HTTP error."""
    return {"status": status}


class FakeLLM:
    """Plays `script` in order, or asks `respond(request)` for each reply."""

    def __init__(self, script=(), respond=None):
        self.requests = []
        self.script = list(script)
        self.respond = respond
        self.lock = threading.Lock()
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                with fake.lock:
                    fake.requests.append(request)
                    if not fake.respond:
                        reply = fake.script.pop(0) if fake.script else say("(the test script has no more replies)")
                if fake.respond:
                    reply = fake.respond(request)
                self.reply(reply, request["model"])

            def reply(self, reply, model):
                status = reply.get("status", 200)
                if status == 200:
                    tokens = reply["tokens"]
                    reason = "tool_calls" if reply["message"].get("tool_calls") else "stop"
                    body = {
                        "id": "fake", "object": "chat.completion", "created": 0, "model": model,
                        "choices": [{"index": 0, "finish_reason": reason, "message": reply["message"]}],
                        "usage": {"prompt_tokens": tokens, "completion_tokens": 5, "total_tokens": tokens + 5},
                    }
                else:
                    body = {"error": {"message": f"fake error {status}", "code": status}}
                data = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("retry-after-ms", "1")
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class StageTest(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cwd = pathlib.Path(folder.name).resolve()

    def write(self, path, content):
        target = self.cwd / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content if isinstance(content, str) else json.dumps(content))
        return target

    def llm(self, *script, respond=None):
        fake = FakeLLM(script, respond)
        self.addCleanup(fake.close)
        return fake

    def env(self, llm=None, **extra):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("OPENROUTER_", "HARNESS_", "LSP_"))}
        env.update(PYTHONPATH=str(ROOT), PYTHONDONTWRITEBYTECODE="1", NO_PROXY="127.0.0.1",
                   OPENROUTER_API_KEY=API_KEY, OPENROUTER_MODEL="test/primary")
        if llm:
            env["OPENROUTER_BASE_URL"] = llm.url
        env.update({k: str(v) for k, v in extra.items()})
        return env

    def agent(self, llm, prompt, *args, stdin="", timeout=30, **env):
        """Run the agent in the test's directory and return the finished process."""
        return subprocess.run(
            [sys.executable, "-P", "-m", "app.main", "-p", prompt, *args],
            cwd=self.cwd, env=self.env(llm, **env), input=stdin,
            capture_output=True, text=True, timeout=timeout,
        )

    def ok(self, process):
        self.assertEqual(process.returncode, 0, f"the agent crashed:\n{process.stderr[-3000:]}")
        return process.stdout

    def run_tool(self, name, args, **env):
        """Have the model make one tool call; return the result the agent sent back."""
        llm = self.llm(call((name, args)), say("done"))
        self.ok(self.agent(llm, "go", **env))
        return self.results(llm.requests[1])[-1]

    @staticmethod
    def results(request):
        return [m["content"] for m in request["messages"] if m["role"] == "tool"]

    @staticmethod
    def tool_names(request):
        return [t["function"]["name"] for t in request.get("tools") or []]

    @staticmethod
    def system(request):
        return "\n".join(m["content"] for m in request["messages"] if m["role"] == "system")

    def assert_calls_answered(self, request):
        """Every tool call needs exactly one result, or real providers reject the request."""
        asked = [c["id"] for m in request["messages"] for c in m.get("tool_calls") or []]
        answered = [m["tool_call_id"] for m in request["messages"] if m["role"] == "tool"]
        self.assertEqual(sorted(asked), sorted(answered), "tool calls and tool results do not match up")
