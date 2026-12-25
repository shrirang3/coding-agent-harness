# Part 1: A loop you can leave alone (stages 19-22)

Your agent works when the model behaves. These stages make it work when the model doesn't.

## Stage 19: Build a tool registry

Right now `agent_loop` picks a tool with a long `if/elif` chain. If the model invents a tool name, no branch matches and that call gets no result. Real providers then reject the next request, because every tool call must have an answer.

A **registry** fixes both problems: a dictionary from tool name to function. Later stages, MCP above all, add tools while the program runs, which a dictionary allows and an `if/elif` chain does not.

**Step 1.** Move each branch into a function that takes `args` and `ctx` and *returns* a string. `ctx` carries the things some tools need.

```python
def read_file(args, ctx):
    return pathlib.Path(args["path"]).read_text()
```

**Step 2.** Register them, then write one function that runs any tool.

```python
HANDLERS = {"Read": read_file, "Write": write_file, "bash": run_bash, "skill": use_skill, "LSP": use_lsp}

def run_tool(name, arguments, ctx):
    if name not in HANDLERS:
        return f"Error: unknown tool {name}. Available: {', '.join(HANDLERS)}"
    try:
        return HANDLERS[name](json.loads(arguments), ctx)
    except Exception as e:
        return f"Error executing {name}: {e}"
```

**Step 3.** The loop shrinks to this:

```python
ctx = {"client": client, "lsp": lsp_client}
for t in response.tool_calls:
    result = run_tool(t.function.name, t.function.arguments, ctx)
    messages.append({"role": "tool", "tool_call_id": t.id, "content": result})
```

**Tests.** The model calls a tool named `Teleport` and then `bash` in the same turn. Both must get a result, and the first must say `unknown tool`.

**Notes**
- Run `./check 1-19` often here. This is a refactor, so the first 18 stages must stay green.
- Listing the available tools in the error lets the model correct itself on the next turn.

**Learn more:** [Tool Schemas from First Principles](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/02-tool-schemas-from-first-principles/) · [Writing a Tool Dispatcher](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/03-writing-a-tool-dispatcher/) · [Tool Errors as Observations](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/05-tool-errors-as-observations/) · [Designing Tools Models Can Use](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/06-designing-tools-models-can-use/) · [Testing Tools in Isolation](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/11-testing-tools-in-isolation/) · [Handling Malformed Actions](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/05-handling-malformed-actions/) · [The Core Loop & Tool Registry](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/02-the-core-loop-tool-registry/)

## Stage 20: Know when to stop

`while True` trusts the model to finish. A confused model repeats itself forever, and since every turn resends the whole history, each turn costs more than the last.

Replace the endless loop with a budget:

```python
MAX_STEPS = int(os.getenv("HARNESS_MAX_STEPS", "50"))
```

```python
for _ in range(MAX_STEPS):
    ...
sys.exit(f"Stopped: step limit of {MAX_STEPS} reached")
```

`sys.exit` with a string prints it to stderr and exits with code 1, so scripts can tell "finished" from "gave up".

**Tests.** The model asks for 20 tool calls with `HARNESS_MAX_STEPS=3`. The agent must make exactly 3 requests, exit with code 1, and mention the `step limit`.

**Go further.** Stop when the model makes the same call with the same arguments three times in a row.

**Learn more:** [Token Budgets & Cost Math](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/08-token-budgets-cost-math/) · [The Agent Loop in 120 Lines](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/01-the-agent-loop-in-120-lines/) · [ReAct: Reason, Act, Observe](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/02-react-reason-act-observe/) · [Stop Conditions & Max Steps](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/03-stop-conditions-max-steps/) · [Cost and Step Budgets](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/11-cost-and-step-budgets/) · [Debugging a Stuck Loop](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/12-debugging-a-stuck-loop/)

## Stage 21: Tame the shell

Three things go wrong with a naive shell tool: a command hangs, a command fails silently, or a command prints 5 MB and fills the context window.

**Step 1: timeout.** Start the command in its own process group, so that you can stop it together with its children:

```python
def run_bash(args, ctx):
    process = subprocess.Popen(args["command"], shell=True, text=True, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        output, _ = process.communicate(timeout=BASH_TIMEOUT)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        output, _ = process.communicate()
        return f"{output}\n[timed out after {BASH_TIMEOUT}s]"
    return output if process.returncode == 0 else f"{output}\n[exit code {process.returncode}]"
```

`BASH_TIMEOUT` comes from `HARNESS_BASH_TIMEOUT` (default 120).

**Step 2: size limit.** Keep both ends. The start shows what ran, and the end usually holds the error. Apply this in `run_tool`, so every tool benefits.

```python
def shorten(text):
    if len(text) <= MAX_TOOL_OUTPUT:
        return text
    half = MAX_TOOL_OUTPUT // 2
    return f"{text[:half]}\n[... {len(text) - 2 * half} characters truncated ...]\n{text[-half:]}"
```

`MAX_TOOL_OUTPUT` comes from `HARNESS_MAX_TOOL_OUTPUT` (default 30000).

**Tests.** A command that sleeps must report `timed out`, `exit 3` must report `exit code 3`, and 20,000 lines of output must shrink but keep `FIRST` and `LAST`.

**Go further.** Commands inherit your environment, including `OPENROUTER_API_KEY`. Pass `Popen` an `env` without it.

**Learn more:** [Tool Results That Fit the Context](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/09-tool-results-that-fit-the-context/) · [Running Code in a Sandbox](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/03-running-code-in-a-sandbox/) · [Terminal Agents](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/09-terminal-agents/) · [Secrets and Credentials](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/08-secrets-and-credentials/)

## Stage 22: Edit part of a file

`Write` replaces a whole file. For a one-line change, the model must reproduce every other line perfectly, which is slow, costly and risky. An `Edit` tool sends only the change.

**Step 1.** Add the schema to `TOOLS`. Every later tool follows the same shape.

```python
{
    "type": "function",
    "function": {
        "name": "Edit",
        "description": "Replace text in a file. old_string must match exactly once.",
        "parameters": {
            "type": "object",
            "required": ["path", "old_string", "new_string"],
            "properties": {
                "path": {"type": "string"},
                "old_string": {"type": "string"},
                "new_string": {"type": "string"},
            },
        },
    },
}
```

**Step 2.** Refuse anything ambiguous, and say why:

```python
count = text.count(args["old_string"])
if count != 1:
    raise ValueError(f"old_string must match exactly once, found {count} matches")
```

Raising is enough, because `run_tool` turns the exception into an observation.

**Tests.** One match is replaced. Zero or two matches return an error and leave the file untouched.

**Notes**
- After saving, call `lsp_sync_write` as `Write` does, or the language server will see stale code. A shared `save()` helper avoids forgetting.

**Learn more:** [Idempotency and Side Effects](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/07-idempotency-and-side-effects/) · [Anatomy of a Coding Agent](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/01-anatomy-of-a-coding-agent/) · [File Read, Edit & Search Tools](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/02-file-read-edit-search-tools/)
