# Part 9: Agent teams (stages 41-43)

In stage 32 every subagent was the same. A team works better when its members differ: in what they are told, in what they are allowed to do, and in whose work they check.

## Stage 41: Give each agent a role

A role is a file, `.harness/agents/researcher.md`:

```markdown
---
description: Finds facts on the web and returns them with their URLs.
tools: WebSearch, FetchPage
---
You are a careful researcher. Compare at least two sources, and give the URL for every fact.
```

This researcher reads pages written by strangers, but it has no `bash` and no `Write`. A page that tricks it cannot do much.

**Step 1.** Load a role:

```python
ROLES = pathlib.Path(".harness/agents")

def load_role(name):
    path = ROLES / f"{pathlib.Path(name).name}.md"
    if not path.exists():
        raise ValueError(f"no role named {name}")
    _, header, body = path.read_text().split("---", 2)
    meta = dict(line.split(": ", 1) for line in header.strip().splitlines())
    return meta, body.strip()
```

**Step 2.** Give the `Agent` schema an optional `role`. In `delegate`, when there is one, put the role's text in a system message and keep only its tools:

```python
meta, body = load_role(args["role"])
names = [name.strip() for name in meta["tools"].split(",")]
tools = [t for t in tools if t["function"]["name"] in names]
messages.insert(0, {"role": "system", "content": body})
```

**Step 3.** Tell the main agent which roles exist. Build a text with one line per role, `- researcher: Finds facts...`, and add it to `notes` in `main()`, as you did for skills.

**Step 4.** Enforce it. Leaving a tool out of the request does not stop a model from calling it, and `run_tool` runs anything in `HANDLERS`. In `agent_loop`, refuse what was not offered:

```python
offered = {t["function"]["name"] for t in tools}

def run(tool):
    if tool.function.name not in offered:
        return f"Error: unknown tool {tool.function.name}. Available: {', '.join(sorted(offered))}"
    return run_tool(tool.function.name, tool.function.arguments, ctx)
```

**Tests.** The main agent must see the role and its description. The subagent must get the role's text and only its two tools. When it calls `bash` anyway, the command must not run. An unknown role must be an error and must not start a subagent.

**Notes**
- A role with a missing file or no `tools` line fails instead of getting every tool. When a limit is unclear, refuse.
- Write a role like a contract: what it receives, what it returns, and what it must not do.
- Your forked skills from stage 13 still get every tool. The same idea works there.

**Learn more:** [Role Design and Specialization](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/10-role-design-specialization/) · [Least-Privilege Tools](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/04-least-privilege-tools/) · [Orchestrator–Worker](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/02-orchestrator-worker/)

## Stage 42: Get a second opinion

`--verify` needs a command that can judge the work. No command can tell you whether a research answer is right. For that, use a second agent with a clean history. It has not seen the author's reasoning, so it is less likely to repeat the same mistake.

**Step 1.** The reviewer can look, but not change anything:

```python
REVIEW_TOOLS = ("Read", "SearchDocs", "WebSearch", "FetchPage")

def review(client, task, answer):
    tools = [t for t in TOOLS if t["function"]["name"] in REVIEW_TOOLS]
    prompt = (f"Task:\n{task}\n\nAnswer from another agent:\n{answer}\n\n"
              "Check it. Open the files or pages yourself instead of trusting the answer. "
              "If it is right and complete, reply only APPROVED. Otherwise list the problems.")
    return agent_loop(client, [{"role": "user", "content": prompt}], tools=tools) or ""
```

**Step 2.** Add a `--review` flag. After the answer and before `--verify`:

```python
if args.review:
    for attempt in range(2):
        verdict = review(client, args.p, result)
        if verdict.strip().startswith("APPROVED"):
            break
        print(f"[review {attempt + 1}] {verdict}", file=sys.stderr)
        messages.append({"role": "user", "content": f"A reviewer found problems:\n{verdict}\n\nFix them, then give the full answer again."})
        result = agent_loop(client, messages, lsp_client=lsp_client)
    else:
        print("[the final answer was not approved by a reviewer]", file=sys.stderr)
```

A `for` loop's `else` runs only when the loop ended without `break`.

**Tests.** The reviewer must get the task and the answer in a clean history, with no `Write`, `Edit`, `bash` or `Agent`. "NOT APPROVED" is not an approval. After two rejections the last answer is printed anyway, with a warning on stderr.

**Notes**
- It comes before `--verify`, because a review can lead to changes that need checking.
- A failed `--verify` is a fact, so it exits with 1. A review is an opinion, so it only warns.
- Two copies of one model share blind spots. A different model makes a better reviewer.
- A review at least doubles the cost. Use it when a wrong answer is expensive.

**Learn more:** [Debate and Critique](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/06-debate-and-critique/) · [Reflection & Self-Critique](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/05-reflection-self-critique/)

## Stage 43: Share notes between agents

Parallel subagents cannot see each other. If one finds that the API moved to v2, the others keep working with v1. Give them a **blackboard**: one list that everyone can add to and read.

```python
BOARD = []

def share_note(args, ctx):
    BOARD.append(args["note"])
    return "Shared"

def read_notes(args, ctx):
    return "\n".join(f"- {note}" for note in BOARD) or "No notes yet."
```

Register `ShareNote` (required: `note`) and `ReadNotes` (no parameters) in `HANDLERS` and `TOOLS`. Say in the descriptions when to use them: share what other agents need to know, and read before starting.

**Tests.** Two subagents run at the same time. A note from one must be readable by the other.

**Notes**
- This works because subagents are threads in one process and share its memory. Agents on different machines would need a database or a message queue.
- `list.append` is safe to call from several threads. Changing a note that is already there would need a lock.
- A role gets these tools only if its `tools` line lists them.
- Notes spread trust as well as facts. If a researcher copies text from a web page into a note, an agent with `bash` may read it.

**Learn more:** [Shared Blackboards](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/05-shared-blackboards/) · [Message Passing and Mailboxes](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/08-message-passing-mailboxes/) · [Failure Modes of Swarms](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/11-failure-modes-of-swarms/)
