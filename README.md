<h1 align="center">Coding Agent Harness</h1>

<p align="center">
  <strong>A coding agent without a framework</strong> — the model asks, the harness decides.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/python-3.14+-3776AB?logo=python&logoColor=white">
  <img alt="uv" src="https://img.shields.io/badge/uv-package-DE5FE9?logo=uv&logoColor=white">
  <img alt="OpenRouter" src="https://img.shields.io/badge/OpenRouter-any%20model-6467F2">
  <img alt="MCP" src="https://img.shields.io/badge/MCP-client%20%2B%20server-000000">
  <img alt="LSP" src="https://img.shields.io/badge/LSP-diagnostics-4B8BBE">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white">
</p>

---

A command-line agent that reads, edits and runs code in your project, researches the web,
splits work between parallel subagents and checks its own results. About 1,000 lines of
Python, with the `openai` client as the only dependency.

<br>

## Install

```bash
git clone https://github.com/shrirang3/coding-agent-harness && cd coding-agent-harness
uv tool install .
export OPENROUTER_API_KEY=...

cd ~/your-project
harness -p "test_calc.py fails. Find the bug and fix it." --verify "python3 test_calc.py"
```

<br>

## Architecture

```
                 ┌─────────┐
                 │  model  │
                 └──▲───┬──┘
           messages │   │ tool calls
                 ┌──┴───▼──┐      ┌─────────────┐      ┌───────────────────────────┐
  prompt ───────►│  agent  │─────►│ permissions │─────►│ files · bash · web · docs │
  answer ◄───────│  loop   │◄──┐  └─────────────┘      │ LSP · MCP · skills        │
                 └──▲───┬──┘   │                       └─────────────┬─────────────┘
                    │   │      └──────────── results ────────────────┘
             answer │   │ task
                 ┌──┴───▼──┐
                 │subagents│  same loop, clean history, fewer tools
                 └─────────┘
```

**The invariant:** every tool call gets exactly one result, even when the tool is unknown,
denied or crashes. The message list is the whole state, so a run can be resumed, compacted
or handed to another model.

**Layout:**

```
app/main.py         command line, sessions, verification
app/agent.py        agent loop, compaction, subagents, planning, review
app/tools.py        tool handlers, tracing
app/schemas.py      tool definitions sent to the model
app/permissions.py  allow, ask and deny rules
app/skills.py       skills and roles
app/web.py          web search and page reading
app/lsp_client.py   language server client
app/mcp_client.py   MCP client            app/mcp_server.py   example MCP server
app/server.py       HTTP endpoint         app/evals.py        task runner
```

<br>

## Features

- **Parallel subagents** with roles that limit their tools, and a shared board for findings
- **Self-checking:** `--verify` trusts an exit code, `--review` asks a second agent
- **Planning:** `--plan` writes the steps first, then works through them
- **Sessions:** `--session NAME` continues an earlier conversation
- **Context control:** long histories are compacted, skills load only when needed
- **Web research** with sources, marked as untrusted to lower the risk of prompt injection
- **Live diagnostics:** type errors from a language server follow every edit
- **MCP:** tools from any stdio server, under the same permission rules
- **Model fallback** on rate limits and outages
- **Tracing and evals:** one JSON line per step, and tasks judged by their outcome

<br>

## Setup

Keys and models: see [`.env.example`](.env.example). Web search needs a [Tavily](https://tavily.com)
key in `TAVILY_API_KEY`. Useful extras: `HARNESS_MAX_STEPS` (default 50), `HARNESS_BASH_TIMEOUT`
(120 seconds) and `HARNESS_TRACE` (a file for the trace).

**Your project can add:**

| Path | Purpose |
|---|---|
| `AGENTS.md` | Instructions for every run |
| `.harness/settings.json` | Permission rules |
| `.harness/agents/NAME.md` | Subagent roles |
| `.claude/skills/NAME/SKILL.md` | Skills |
| `.mcp.json` | MCP servers |

**Permissions.** `bash` runs without asking by default. Change that in `.harness/settings.json`:

```json
{"ask": ["bash", "Write"], "deny": ["bash(*rm *)"]}
```

**Docker.** Limits the agent, `bash` included, to one folder:

```bash
docker build -t harness .
docker run --rm -i --env-file /path/to/.env -v "$PWD:/workspace" harness -p "Fix the failing test"
```

**HTTP.** `POST /run` with a bearer token, on localhost only:

```bash
HARNESS_SERVER_TOKEN=... uv run --env-file .env python -m app.server
```

<br>

## Tradeoffs

| Decision | Cost | Why worth it |
|---|---|---|
| No agent framework | More code to maintain | Every step is visible and easy to change |
| Only subagents run in parallel | Other tools wait their turn | A write followed by a command depends on the order |
| Trigram search over `docs/` | No synonyms | No embedding model or index to run |
| Command patterns as permission rules | Can be worked around | Simple for everyday use; the container is the real boundary |

## Future scope

- **Crash-safe runs:** save every step, not only the finished run
- **Token budgets** shared by all agents of a run
- **Service mode:** a job queue on Postgres, several workers and live progress events
