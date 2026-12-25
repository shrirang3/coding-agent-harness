"""Stages 19-38: the ones you build. Each has a tutorial in roadmap/."""

import json
import pathlib
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

from tests.support import ROOT, StageTest, call, fail, say


class Stage19(StageTest):
    "Build a tool registry"

    def test_unknown_tool_gets_an_answer(self):
        llm = self.llm(call(("Teleport", {}), ("bash", {"command": "echo fine"})), say("done"))
        self.assertEqual(self.ok(self.agent(llm, "go")).strip(), "done")
        self.assert_calls_answered(llm.requests[1])
        unknown, fine = self.results(llm.requests[1])
        self.assertIn("unknown tool", unknown.lower())
        self.assertIn("fine", fine)


class Stage20(StageTest):
    "Know when to stop"

    def test_step_limit(self):
        llm = self.llm(*[call(("bash", {"command": f"echo {i}"})) for i in range(20)])
        process = self.agent(llm, "go", HARNESS_MAX_STEPS=3)
        self.assertEqual(len(llm.requests), 3)
        self.assertEqual(process.returncode, 1)
        self.assertIn("step limit", process.stderr.lower())


class Stage21(StageTest):
    "Tame the shell"

    def test_timeout(self):
        started = time.monotonic()
        result = self.run_tool("bash", {"command": "echo begun; sleep 15"}, HARNESS_BASH_TIMEOUT=1)
        self.assertLess(time.monotonic() - started, 10)
        self.assertIn("timed out", result.lower())

    def test_exit_code(self):
        self.assertIn("exit code 3", self.run_tool("bash", {"command": "exit 3"}).lower())

    def test_long_output_keeps_both_ends(self):
        result = self.run_tool("bash", {"command": "echo FIRST; seq 1 20000; echo LAST"}, HARNESS_MAX_TOOL_OUTPUT=1000)
        self.assertLess(len(result), 1200)
        for part in ("FIRST", "LAST", "truncated"):
            self.assertIn(part, result)


class Stage22(StageTest):
    "Edit part of a file"

    def test_replaces_one_match(self):
        self.write("m.py", "a = 1\nb = 2\n")
        self.run_tool("Edit", {"path": "m.py", "old_string": "b = 2", "new_string": "b = 3"})
        self.assertEqual((self.cwd / "m.py").read_text(), "a = 1\nb = 3\n")

    def test_refuses_zero_or_many_matches(self):
        self.write("m.py", "x = 1\nx = 1\n")
        for old in ("nope", "x = 1"):
            result = self.run_tool("Edit", {"path": "m.py", "old_string": old, "new_string": "y"})
            self.assertIn("error", result.lower())
        self.assertEqual((self.cwd / "m.py").read_text(), "x = 1\nx = 1\n")


class Stage23(StageTest):
    "Write an MCP server"

    def test_discover_list_and_call(self):
        meta = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                "io.modelcontextprotocol/clientCapabilities": {}}
        requests = [("server/discover", {}), ("tools/list", {}),
                    ("tools/call", {"name": "word_count", "arguments": {"text": "one two  three"}}),
                    ("no/such/method", {})]
        lines = [json.dumps({"jsonrpc": "2.0", "id": i, "method": m, "params": {**p, "_meta": meta}})
                 for i, (m, p) in enumerate(requests)]
        process = subprocess.run([sys.executable, "-P", "-m", "app.mcp_server"], input="\n".join(lines) + "\n",
                                 cwd=self.cwd, env=self.env(), capture_output=True, text=True, timeout=10)
        self.assertEqual(process.returncode, 0, process.stderr)
        discover, listing, count, unknown = [json.loads(line) for line in process.stdout.splitlines()]
        self.assertIn("2026-07-28", discover["result"]["supportedVersions"])
        self.assertIn("tools", discover["result"]["capabilities"])
        self.assertEqual([t["name"] for t in listing["result"]["tools"]], ["word_count"])
        self.assertEqual(listing["result"]["tools"][0]["inputSchema"]["required"], ["text"])
        self.assertEqual(count["result"]["content"], [{"type": "text", "text": "3"}])
        self.assertEqual((count["id"], count["result"]["resultType"]), (2, "complete"))
        self.assertEqual(unknown["error"]["code"], -32601)


class Stage24(StageTest):
    "Write an MCP client"

    def servers(self, **extra):
        demo = {"command": sys.executable, "args": [str(ROOT / "tests" / "fake_mcp.py")]}
        self.write(".mcp.json", {"mcpServers": {**extra, "demo": demo}})

    def test_offers_and_calls_server_tools(self):
        self.servers()
        llm = self.llm(call(("mcp__demo__echo", {"text": "hi"})), say("done"))
        self.ok(self.agent(llm, "go"))
        self.assertIn("mcp__demo__echo", self.tool_names(llm.requests[0]))
        self.assertIn("echo: hi", self.results(llm.requests[1])[0])

    def test_a_broken_server_does_not_stop_the_agent(self):
        self.servers(missing={"command": "no-such-command-xyz"},
                     crash={"command": sys.executable, "args": ["-c", "raise SystemExit(1)"]})
        llm = self.llm(say("done"))
        self.assertEqual(self.ok(self.agent(llm, "go")).strip(), "done")
        self.assertIn("mcp__demo__echo", self.tool_names(llm.requests[0]))


class Stage25(StageTest):
    "Ask permission"

    def test_deny(self):
        self.write(".harness/settings.json", {"deny": ["bash(*rm *)", "Write"]})
        self.write("keep.txt", "data")
        self.assertIn("denied", self.run_tool("bash", {"command": "echo hi && rm keep.txt"}).lower())
        self.assertIn("denied", self.run_tool("Write", {"path": "keep.txt", "content": ""}).lower())
        self.assertIn("hi", self.run_tool("bash", {"command": "echo hi"}))
        self.assertEqual((self.cwd / "keep.txt").read_text(), "data")

    def test_ask(self):
        self.write(".harness/settings.json", {"ask": ["bash"]})
        for answer, ran in (("y\n", True), ("n\n", False), ("", False)):
            llm = self.llm(call(("bash", {"command": "echo RAN-IT"})), say("done"))
            process = self.agent(llm, "go", stdin=answer)
            self.ok(process)
            self.assertIn("echo RAN-IT", process.stderr, "show the exact action being approved")
            self.assertEqual("denied" not in self.results(llm.requests[1])[0].lower(), ran, f"answer {answer!r}")


class Stage26(StageTest):
    "Stay in the workspace"

    def test_file_tools_cannot_leave(self):
        with tempfile.TemporaryDirectory() as other:
            outside = pathlib.Path(other).resolve() / "secret.txt"
            outside.write_text("TOP SECRET")
            (self.cwd / "link").symlink_to(outside.parent)
            for path in (str(outside), f"../{outside.parent.name}/secret.txt", "link/secret.txt"):
                self.assertNotIn("TOP SECRET", self.run_tool("Read", {"path": path}))
                self.assertIn("outside", self.run_tool("Write", {"path": path, "content": "gone"}).lower())
            self.assertEqual(outside.read_text(), "TOP SECRET")
        self.write("ok.txt", "fine")
        self.assertIn("fine", self.run_tool("Read", {"path": str(self.cwd / "ok.txt")}))


class Stage27(StageTest):
    "Remember across runs"

    def test_project_instructions_and_facts(self):
        self.write("AGENTS.md", "Always use tabs.")
        self.run_tool("Remember", {"fact": "Tests run with make check."})
        llm = self.llm(say("ok"))
        self.ok(self.agent(llm, "hi"))
        self.assertIn("Always use tabs.", self.system(llm.requests[0]))
        self.assertIn("Tests run with make check.", self.system(llm.requests[0]))


class Stage28(StageTest):
    "Compact a long conversation"

    def test_old_history_becomes_a_summary(self):
        self.write("AGENTS.md", "PROJECT RULES")
        self.write("big.txt", "BULK " * 500)
        llm = self.llm(call(("Read", {"path": "big.txt"}), tokens=5000), say("SUMMARY: only bulk"), say("done"))
        process = self.agent(llm, "THE ORIGINAL TASK", HARNESS_COMPACT_TOKENS=4000)
        self.assertEqual(self.ok(process).strip(), "done")
        summarise, after = llm.requests[1], llm.requests[2]
        self.assertFalse(summarise.get("tools"), "ask for the summary without offering tools")
        self.assertIn("BULK", str(summarise["messages"]))
        text = str(after["messages"])
        for part in ("SUMMARY: only bulk", "THE ORIGINAL TASK", "PROJECT RULES"):
            self.assertIn(part, text)
        self.assertNotIn("BULK", text)
        self.assert_calls_answered(after)


class Stage29(StageTest):
    "Search your documents"

    def test_best_match_first(self):
        self.write("docs/auth.md", "Authentication: users log in with a passkey.\n")
        self.write("docs/errors.md", "ERR-4012 means the payment gateway refused the card.\n")
        self.write("docs/deploy.md", "Deployment: ship a release by pushing a tag.\n")
        for query, file in (("ERR-4012", "errors"), ("authenticating a user", "auth"), ("deploymnt", "deploy")):
            result = self.run_tool("SearchDocs", {"query": query})
            self.assertIn(f"docs/{file}.md", result.splitlines()[0], query)
        self.assertIn("no results", self.run_tool("SearchDocs", {"query": "zzzz qqqq"}).lower())


class Stage30(StageTest):
    "Plan before acting"

    def test_each_step_is_followed(self):
        llm = self.llm(say('{"steps": ["inspect the code", "fix the bug"]}'), say("inspected"), say("fixed"))
        self.assertEqual(self.ok(self.agent(llm, "THE GOAL", "--plan")).strip(), "fixed")
        self.assertFalse(llm.requests[0].get("tools"), "planning must not be able to act")
        self.assertIn("inspect the code", llm.requests[1]["messages"][-1]["content"])
        for part in ("THE GOAL", "inspected", "fix the bug"):
            self.assertIn(part, str(llm.requests[2]["messages"]))


class Stage31(StageTest):
    "Verify the result"

    def test_failed_check_goes_back_to_the_model(self):
        llm = self.llm(say("All done!"), call(("Write", {"path": "out.txt", "content": "yes"})), say("Now it is."))
        process = self.agent(llm, "go", "--verify", "echo checking; test -f out.txt")
        self.assertEqual(self.ok(process).strip(), "Now it is.")
        self.assertIn("checking", llm.requests[1]["messages"][-1]["content"])

    def test_gives_up_after_three_rounds(self):
        llm = self.llm(*[say("done, honest") for _ in range(10)])
        self.assertEqual(self.agent(llm, "go", "--verify", "false").returncode, 1)
        self.assertEqual(len(llm.requests), 3)


class Stage32(StageTest):
    "Delegate to parallel subagents"

    def test_parallel_with_fresh_context(self):
        together = threading.Barrier(2)

        def respond(request):
            if "MAIN TASK" not in str(request["messages"]):
                self.assertNotIn("Agent", self.tool_names(request), "subagents must not spawn subagents")
                together.wait(8)  # fails unless both subagents are running at once
                return say("answer to " + request["messages"][-1]["content"])
            if self.results(request):
                return say("done")
            return call(("Agent", {"prompt": "part A"}), ("Agent", {"prompt": "part B"}))

        llm = self.llm(respond=respond)
        self.assertEqual(self.ok(self.agent(llm, "MAIN TASK")).strip(), "done")
        first, second = self.results(llm.requests[-1])
        self.assertIn("answer to part A", first)
        self.assertIn("answer to part B", second)


class Stage33(StageTest):
    "Trace every step"

    def test_one_json_line_per_event(self):
        llm = self.llm(call(("bash", {"command": "echo hi"}), tokens=70), say("done"))
        self.ok(self.agent(llm, "go", HARNESS_TRACE=self.cwd / "trace.jsonl"))
        events = [json.loads(line) for line in (self.cwd / "trace.jsonl").read_text().splitlines()]
        self.assertEqual([e["type"] for e in events], ["llm", "tool", "llm"])
        self.assertEqual((events[0]["input_tokens"], events[0]["output_tokens"]), (70, 5))
        self.assertEqual(events[1]["name"], "bash")
        self.assertTrue(all(e["duration_ms"] >= 0 for e in events))


class Stage34(StageTest):
    "Measure with evals"

    def test_judges_the_outcome_not_the_claim(self):
        self.write("evals.jsonl", "\n".join(json.dumps(task) for task in [
            {"name": "honest", "prompt": "WRITE", "check": "test -f out.txt"},
            {"name": "liar", "prompt": "LIE", "check": "test -f out.txt"},
        ]))

        def respond(request):
            if "LIE" in str(request["messages"]):
                return say("I created out.txt!")
            return say("ok") if self.results(request) else call(("Write", {"path": "out.txt", "content": "hi"}))

        process = subprocess.run([sys.executable, "-P", "-m", "app.evals", "evals.jsonl"], cwd=self.cwd,
                                 env=self.env(self.llm(respond=respond)), capture_output=True, text=True, timeout=60)
        self.assertIn("PASS honest", process.stdout, process.stderr)
        self.assertIn("FAIL liar", process.stdout)
        self.assertIn("1/2 passed", process.stdout)
        self.assertEqual(process.returncode, 1)
        self.assertFalse((self.cwd / "out.txt").exists(), "each task needs its own folder")


class Stage35(StageTest):
    "Fall back to another model"

    def test_uses_the_backup(self):
        llm = self.llm(respond=lambda r: fail(429) if r["model"] == "test/primary" else say("from the backup"))
        process = self.agent(llm, "hi", OPENROUTER_FALLBACK_MODEL="test/backup")
        self.assertEqual(self.ok(process).strip(), "from the backup")


class Stage36(StageTest):
    "Resume a session"

    def test_conversation_continues(self):
        self.ok(self.agent(self.llm(say("Hello Ada")), "I am Ada", "--session", "s1"))
        llm = self.llm(say("Ada"))
        self.ok(self.agent(llm, "Who am I?", "--session", "s1"))
        talk = [(m["role"], m["content"]) for m in llm.requests[0]["messages"] if m["role"] != "system"]
        self.assertEqual(talk, [("user", "I am Ada"), ("assistant", "Hello Ada"), ("user", "Who am I?")])


class Stage37(StageTest):
    "Serve it over HTTP"

    def test_needs_a_token(self):
        command = [sys.executable, "-P", "-m", "app.server", "--port"]
        refused = subprocess.run([*command, "0"], cwd=self.cwd, env=self.env(), capture_output=True, timeout=10)
        self.assertNotEqual(refused.returncode, 0, "this service can run shell commands: refuse to start without a token")

        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        process = subprocess.Popen([*command, str(port)], cwd=self.cwd, stderr=subprocess.DEVNULL,
                                   env=self.env(self.llm(say("finished")), HARNESS_SERVER_TOKEN="tok"))
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)

        def post(token):
            request = urllib.request.Request(f"http://127.0.0.1:{port}/run", json.dumps({"prompt": "hi"}).encode(),
                                             {"Authorization": f"Bearer {token}"})
            for _ in range(100):
                try:
                    with urllib.request.urlopen(request, timeout=10) as response:
                        return response.status, json.load(response)
                except urllib.error.HTTPError as error:
                    with error:
                        return error.code, None
                except urllib.error.URLError:
                    time.sleep(0.1)  # still starting
            self.fail("the server never started")

        self.assertEqual(post("wrong")[0], 401)
        self.assertEqual(post("tok"), (200, {"result": "finished"}))


class Stage38(StageTest):
    "Ship it in a container"

    def test_dockerfile(self):
        lines = [line.split() for line in (ROOT / "Dockerfile").read_text().splitlines() if line.strip()]
        users = [line[1] for line in lines if line[0] == "USER"]
        self.assertTrue(users and users[-1] not in ("root", "0"), "run as a non-root user")
        self.assertIn(".env", (ROOT / ".dockerignore").read_text().split(), "keep your key out of the image")
