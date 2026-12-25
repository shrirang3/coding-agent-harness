"""Stages 1-18: what the transferred code already does. Keep these green."""

import shlex
import sys

from tests.support import ROOT, StageTest, call, say

LSP = {"LSP_COMMAND": shlex.join([sys.executable, str(ROOT / "tests" / "fake_lsp.py")])}


def skill(body, extra=""):
    return f"---\nname: demo\ndescription: Greets people politely\n{extra}---\n{body}\n"


class Stage1(StageTest):
    "Talk to the model"

    def test_prints_the_answer(self):
        llm = self.llm(say("hello there"))
        self.assertEqual(self.ok(self.agent(llm, "hi")).strip(), "hello there")
        self.assertEqual(llm.requests[0]["model"], "test/primary")
        self.assertEqual(llm.requests[0]["messages"][-1], {"role": "user", "content": "hi"})


class Stage2(StageTest):
    "Advertise the Read tool"

    def test_read_is_offered(self):
        llm = self.llm(say("ok"))
        self.ok(self.agent(llm, "hi"))
        self.assertIn("Read", self.tool_names(llm.requests[0]))


class Stage3(StageTest):
    "Execute the Read tool"

    def test_returns_file_contents(self):
        self.write("a.txt", "alpha")
        self.assertEqual(self.run_tool("Read", {"path": "a.txt"}), "alpha")


class Stage4(StageTest):
    "Loop until the model is done"

    def test_several_calls_over_several_turns(self):
        self.write("a.txt", "alpha")
        self.write("b.txt", "beta")
        llm = self.llm(
            call(("Read", {"path": "a.txt"}), ("Read", {"path": "b.txt"})),
            call(("Read", {"path": "missing.txt"})),
            say("finished"),
        )
        self.assertEqual(self.ok(self.agent(llm, "go")).strip(), "finished")
        self.assertEqual(self.results(llm.requests[2])[:2], ["alpha", "beta"])
        self.assertIn("missing.txt", self.results(llm.requests[2])[2])
        self.assert_calls_answered(llm.requests[2])


class Stage5(StageTest):
    "Write files"

    def test_writes(self):
        self.run_tool("Write", {"path": "out.txt", "content": "data"})
        self.assertEqual((self.cwd / "out.txt").read_text(), "data")


class Stage6(StageTest):
    "Run shell commands"

    def test_returns_stdout_and_stderr(self):
        result = self.run_tool("bash", {"command": "echo out; echo err >&2"})
        self.assertIn("out", result)
        self.assertIn("err", result)


class Stage7(StageTest):
    "Advertise skills"

    def test_name_and_description_only(self):
        self.write(".claude/skills/greet/SKILL.md", skill("SECRET BODY"))
        llm = self.llm(say("ok"))
        self.ok(self.agent(llm, "hi"))
        self.assertIn("greet: Greets people politely", self.system(llm.requests[0]))
        self.assertNotIn("SECRET BODY", self.system(llm.requests[0]))


class Stage8(StageTest):
    "Invoke a skill by name"

    def test_slash_name(self):
        self.write(".claude/skills/greet/SKILL.md", skill("Say good morning."))
        llm = self.llm(say("ok"))
        self.ok(self.agent(llm, "/greet"))
        self.assertIn("Say good morning.", llm.requests[0]["messages"][-1]["content"])


class Stage9(StageTest):
    "Pass arguments to a skill"

    def test_substitution(self):
        self.write(".claude/skills/greet/SKILL.md", skill("first=$0 second=$ARGUMENTS[1] all=$ARGUMENTS"))
        llm = self.llm(say("ok"))
        self.ok(self.agent(llm, "/greet Ada Bob"))
        self.assertIn("first=Ada second=Bob all=Ada Bob", llm.requests[0]["messages"][-1]["content"])


class Stage10(StageTest):
    "Stack skills"

    def test_two_skills_share_arguments(self):
        self.write(".claude/skills/one/SKILL.md", skill("ONE $0"))
        self.write(".claude/skills/two/SKILL.md", skill("TWO $0"))
        llm = self.llm(say("ok"))
        self.ok(self.agent(llm, "/one /two x"))
        users = [m["content"] for m in llm.requests[0]["messages"] if m["role"] == "user"]
        self.assertEqual(len(users), 2)
        self.assertIn("ONE x", users[0])
        self.assertIn("TWO x", users[1])


class Stage11(StageTest):
    "Run a script bundled with a skill"

    def test_model_is_told_where_the_skill_lives(self):
        self.write(".claude/skills/greet/SKILL.md", skill("Run scripts/hi.sh"))
        self.write(".claude/skills/greet/scripts/hi.sh", "echo bundled")
        llm = self.llm(call(("bash", {"command": "sh .claude/skills/greet/scripts/hi.sh"})), say("ok"))
        self.ok(self.agent(llm, "/greet"))
        self.assertIn(".claude/skills/greet", llm.requests[0]["messages"][-1]["content"])
        self.assertIn("bundled", self.results(llm.requests[1])[0])


class Stage12(StageTest):
    "Let the model choose a skill"

    def test_skill_tool(self):
        self.write(".claude/skills/greet/SKILL.md", skill("Greet $0 warmly."))
        self.assertIn("Greet Ada warmly.", self.run_tool("skill", {"name": "greet", "arguments": "Ada"}))


class Stage13(StageTest):
    "Run a skill in a subagent"

    def test_only_the_answer_comes_back(self):
        self.write(".claude/skills/research/SKILL.md", skill("LONG INSTRUCTIONS", "context: fork\n"))
        llm = self.llm(call(("skill", {"name": "research"})), say("the finding"), say("done"))
        self.assertEqual(self.ok(self.agent(llm, "MAIN PROMPT")).strip(), "done")
        self.assertNotIn("MAIN PROMPT", str(llm.requests[1]["messages"]))
        self.assertIn("the finding", self.results(llm.requests[2])[0])
        self.assertNotIn("LONG INSTRUCTIONS", self.results(llm.requests[2])[0])


class Stage14(StageTest):
    "Offer the LSP tool"

    def test_only_with_a_language_server(self):
        for env, expected in ((LSP, True), ({}, False)):
            llm = self.llm(say("ok"))
            self.ok(self.agent(llm, "hi", **env))
            self.assertEqual("LSP" in self.tool_names(llm.requests[0]), expected)


class Stage15(StageTest):
    "Go to definition"

    def test_one_based_position(self):
        self.write("m.py", "\ndef area():\n    pass\n\narea()\n")
        result = self.run_tool(
            "LSP", {"operation": "goToDefinition", "filePath": "m.py", "line": 5, "character": 1}, **LSP)
        self.assertIn("m.py:2:5", result)


class Stage16(StageTest):
    "Find references"

    def test_every_use(self):
        self.write("m.py", "def area():\n    pass\n\narea()\n")
        result = self.run_tool(
            "LSP", {"operation": "findReferences", "filePath": "m.py", "line": 1, "character": 5}, **LSP)
        self.assertIn("Found 2 references", result)
        self.assertIn("Line 4:1", result)


class Stage17(StageTest):
    "Keep the analysis current"

    def test_lookup_after_write(self):
        self.write("m.py", "def area():\n    pass\n\narea()\n")
        look = {"operation": "goToDefinition", "filePath": "m.py", "character": 1}
        llm = self.llm(
            call(("LSP", {**look, "line": 4})),
            call(("Write", {"path": "m.py", "content": "\n\n\ndef area():\n    pass\n\narea()\n"})),
            call(("LSP", {**look, "line": 7})),
            say("ok"),
        )
        self.ok(self.agent(llm, "go", **LSP))
        self.assertIn("m.py:4:5", self.results(llm.requests[3])[-1])


class Stage18(StageTest):
    "Repair edits with diagnostics"

    def test_new_errors_reach_the_model_once(self):
        llm = self.llm(
            call(("Write", {"path": "m.py", "content": "x = 1\ny = BAD\n"})),
            call(("bash", {"command": "true"})),
            say("ok"),
        )
        self.ok(self.agent(llm, "go", **LSP))
        first, second = self.results(llm.requests[2])
        self.assertIn("[Line 2:1] BAD is not defined", first)
        self.assertNotIn("BAD", second)
