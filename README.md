# Coding agent harness

A coding agent in about 1,000 lines of Python, with no agent framework. It reads, edits and runs code in your project, checks its own work, uses MCP servers and splits work between parallel subagents. It can also search the web and have a second agent review its answer. The only dependency is the `openai` client.

```sh
harness -p "test_calc.py fails. Find the bug and fix it." --verify "python3 test_calc.py"
```

## How it fits together

```mermaid
flowchart LR
    U[You] --> L[Agent loop]
    L <--> M[Model]
    L <--> P[Permissions]
    P <--> T[Tools]
```

The model never does anything itself. It asks for a tool, the harness decides whether to run it, and the result goes back as a message. This repeats until the model answers without asking for a tool.

| File | Job |
| --- | --- |
| `app/main.py` | Command line, tool schemas, agent loop, compaction, planning, roles, review, sessions |
| `app/tools.py` | Tool handlers, permissions, tracing |
| `app/web.py` | Web search and page reading through Tavily |
| `app/lsp_client.py` | Language Server Protocol over stdio |
| `app/mcp_client.py`, `app/mcp_server.py` | MCP over stdio: a client, and a small example server |
| `app/server.py` | `POST /run` with a bearer token |
| `app/evals.py` | Runs tasks and checks the outcome |

## Implementation notes

### The loop

- **The message list is the whole state.** The model remembers nothing between requests, so the full history is sent every time. That is also why another model can take over halfway, and why saving the list is enough to resume a session.
- **Every tool call gets exactly one result,** even when the tool is unknown, denied or crashes. Providers reject a history with unanswered calls, and an error message lets the model try something else.
- **It always stops.** A run ends after `HARNESS_MAX_STEPS` model calls.

### Tools

- **`Edit` needs exactly one match.** Zero or several matches are an error, so it cannot change the wrong place without anyone noticing.
- **`bash` runs in its own process group,** so a timeout also kills what the command started. The exit code is part of the result.
- **Long output loses its middle.** Errors are usually at the start or the end, so both are kept.
- **Diagnostics arrive on their own.** After a write, new type errors from the language server are added to the tool result. Only errors the model has not seen yet are shown.

### Context

- **Compaction** replaces a long history with a summary, and keeps the system message and the first user message word for word. An empty summary is ignored, so the history is never lost.
- **Knowledge has three levels.** `AGENTS.md` and memory are always in the prompt. Skills cost one line each until they are used. Files in `docs/` cost nothing until they are searched.
- **`SearchDocs` compares three-letter pieces** with cosine similarity. It tolerates typos and needs no embedding model, but it does not know synonyms.

### Subagents

- **Each starts with a clean history** and returns only its answer, so the main context stays small.
- **Only `Agent` calls run in parallel.** A `Write` followed by a `bash` depends on the order, so other tools run one by one.
- **Subagents are not offered the `Agent` tool,** which stops them from multiplying.
- **A role limits what a subagent can do.** A file in `.harness/agents/` holds its instructions and its tools. The loop refuses every tool that was not offered, because a model can ask for one it was never shown.
- **They share findings on a blackboard.** `ShareNote` and `ReadNotes` use one list in memory, which works because subagents are threads in one process.

### Web research

- **Web text is marked as untrusted.** The markers carry a random value, so a page cannot fake the end of its own block.
- **Markers lower the risk of prompt injection but do not remove it.** Give web research to a role that has no `bash` and no `Write`.

### Trust, but verify

- **`--verify` believes the exit code, not the model.** If the command fails, its output goes back to the model. After three failed checks the run exits with 1.
- **`--plan` asks for the steps without offering any tools,** so planning cannot change anything. The code then works through the steps, not the model.
- **`--review` asks a second agent** that sees only the task and the answer, and has only tools that read. Problems go back to the author, twice at most. A review is an opinion, so it warns where `--verify` fails.
- **Evals start each task in an empty folder** and judge the files it leaves behind.

### Models and MCP

- **Fallback is only for temporary errors:** rate limits, server errors and lost connections. A wrong key or a bad request would fail on any model, so those stop the run.
- **MCP tools are named `mcp__server__tool`** and go through the same permission check as built-in ones. A server that does not start is skipped.
- **MCP servers get a minimal environment:** `PATH`, `HOME` and what their config lists. They never see your API key.

## Safety

| Layer | What it does | What it does not do |
| --- | --- | --- |
| Permission rules | Deny a tool or command, or ask first | Command patterns can be worked around |
| Workspace check | Keeps `Read`, `Write` and `Edit` inside the folder, symlinks included | Does not cover `bash` |
| Hidden keys | Removes every `*_API_KEY` variable from the environment of `bash` | Does not hide a `.env` file in the folder |
| Container | Limits everything, `bash` included, to one mounted folder | The network is still open |

**By default `bash` runs without asking.** Add rules in `.harness/settings.json`, or use the container:

```json
{"deny": ["bash(*rm *)"], "ask": ["bash(git push*)", "Write"]}
```

## Use it

You need [uv](https://docs.astral.sh/uv/) and an [OpenRouter](https://openrouter.ai/keys) key. Any OpenAI-compatible endpoint works through `OPENROUTER_BASE_URL`.

```sh
git clone https://github.com/shrirang3/coding-agent-harness && cd coding-agent-harness
uv tool install .
export OPENROUTER_API_KEY=...      # every setting is in .env.example

cd ~/your-project
harness -p "What does this project do?"
```

It works in the folder you run it from.

| Flag | Effect |
| --- | --- |
| `-p "..."` | The task. `/name` at the start runs a skill |
| `--plan` | Plan first, then work step by step |
| `--verify "pytest -q"` | Check the result, and try again if it fails |
| `--review` | Have a second agent check the answer |
| `--session NAME` | Continue an earlier conversation |

**In a container.** Run it from the project you want to work on, not from this folder, because the agent can read a mounted `.env`:

```sh
docker build -t harness .
docker run --rm -i --env-file /path/to/.env -v "$PWD:/workspace" harness -p "Fix the failing test"
```

**Over HTTP.** It listens on `127.0.0.1` only and does not start without a token:

```sh
export HARNESS_SERVER_TOKEN=choose-a-long-random-string      # in both terminals
cp .env.example .env      # then add your key
uv run --env-file .env python -m app.server --port 8000
curl localhost:8000/run -H "Authorization: Bearer $HARNESS_SERVER_TOKEN" -d '{"prompt": "hi"}'
```

### Files it looks for in your project

| Path | Purpose |
| --- | --- |
| `AGENTS.md` | Instructions for every run |
| `.claude/skills/NAME/SKILL.md` | Skills. `context: fork` runs one in a subagent |
| `.harness/agents/NAME.md` | Roles for subagents |
| `.mcp.json` | MCP servers |
| `docs/**/*.md` | What `SearchDocs` searches |
| `.harness/settings.json` | Permission rules |
| `.harness/memory.md`, `.harness/sessions/` | Written by the agent |

### Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `OPENROUTER_MODEL` | `z-ai/glm-5.3:free` | Main model |
| `OPENROUTER_FALLBACK_MODEL` | none | Used when the main model is unavailable |
| `TAVILY_API_KEY` | none | Needed for web search |
| `HARNESS_MAX_STEPS` | 50 | Model calls per agent loop |
| `HARNESS_COMPACT_TOKENS` | 100000 | Prompt size that triggers compaction |
| `HARNESS_BASH_TIMEOUT` | 120 | Seconds per command |
| `HARNESS_MAX_TOOL_OUTPUT` | 30000 | Characters kept per result |
| `HARNESS_TRACE` | off | File for one JSON line per model and tool call |
| `LSP_COMMAND` | off | For example `pyright-langserver --stdio` |

## Known limits

- A subagent that reaches the step limit ends the whole run.
- An MCP server that stops answering blocks the run, because requests have no timeout.
- Sessions are saved when a run ends, so a crash loses that run.
- The HTTP server handles one request at a time.
- Answers are not streamed.

## Acknowledgements

Inspired by the [CodeCrafters Claude Code challenge](https://codecrafters.io/challenges/claude-code) and [Agentic AI from Scratch](https://agentic-ai-from-scratch.vercel.app/).
