# Part 3: Safety (stages 25-26)

Your agent runs any command the model writes, and the model reads files and tool results that other people wrote. Text in those can try to steer it. This is **prompt injection**, and no prompt reliably prevents it, so the limits have to live in your code.

## Stage 25: Ask permission

Rules live in `.harness/settings.json`:

```json
{"deny": ["bash(*rm *)", "Write"], "ask": ["bash(git push*)"]}
```

A rule is a tool name, optionally with a pattern for its command or path. `deny` always wins, `ask` prompts you, and everything else runs.

**Step 1.** Match a rule using the standard library's `fnmatch`:

```python
def matches(rule, name, args):
    tool, _, pattern = rule.partition("(")
    target = args.get("command") or args.get("path") or ""
    return fnmatch.fnmatchcase(name, tool) and (not pattern or fnmatch.fnmatchcase(target, pattern[:-1]))
```

**Step 2.** Decide:

```python
if any(matches(rule, name, args) for rule in rules.get("deny", [])):
    return False
if any(matches(rule, name, args) for rule in rules.get("ask", [])):
    print(f"Allow {name} {json.dumps(args)}? [y/N] ", end="", file=sys.stderr, flush=True)
    return sys.stdin.readline().strip().lower() == "y"
return True
```

**Step 3.** Call it in `run_tool` before the handler. When refused, return `Permission denied` as the result, so the model can try something else.

**Tests.** Denied commands must not run. For `ask`, the exact action must appear on stderr, `y` runs it, and both `n` and no input refuse it.

**Notes**
- No answer means no. A closed stdin returns an empty string, which is not `y`.
- Command patterns are a seat belt, not a wall. `find . -delete` removes files without `rm`. Real isolation comes in stage 38.
- The agent can edit `.harness/settings.json` itself. Consider always denying writes to it.

**Learn more:** [Human Approval Gates](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/08-human-approval-gates/) · [The Agent Threat Model](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/01-the-agent-threat-model/) · [Prompt Injection, Direct & Indirect](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/02-prompt-injection-direct-indirect/) · [Permission Systems](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/06-permission-systems/) · [Human-in-the-Loop Design](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/09-human-in-the-loop-design/) · [Approvals & Undo](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/03-approvals-undo/)

## Stage 26: Stay in the workspace

`Read` accepts any path: `~/.ssh/id_rsa`, `../other-project`, or a symlink that points elsewhere. Resolve the path first, *then* check it:

```python
def workspace_path(path):
    root = pathlib.Path.cwd().resolve()
    full = (root / path).resolve()
    if not full.is_relative_to(root):
        raise ValueError(f"{path} is outside the workspace")
    return full
```

`resolve()` removes `..` and follows symlinks. Joining an absolute path replaces the root, so absolute paths are covered too. Use this function in `Read`, `Write` and `Edit`.

**Tests.** An absolute path, a `../` path and a symlink must all be refused with a message containing `outside`. An absolute path *inside* the workspace must work.

**Notes**
- Checking the text of the path (for example, "contains `..`") misses symlinks.
- `bash` can still read anything you can. That is why stage 38 uses a container.

**Learn more:** [Data Exfiltration Paths](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/03-data-exfiltration-paths/) · [Least-Privilege Tools](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/04-least-privilege-tools/) · [Red-Teaming Your Agent](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/10-red-teaming-your-agent/) · [Permissions & Sandbox](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/06-permissions-sandbox/)
