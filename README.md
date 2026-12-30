# Harness from scratch

A coding agent like Claude Code, built by hand in Python, one small tested stage at a time.

Stages 1-38 are finished and working. Stages 39-46 are a roadmap: each has a short tutorial and a test that fails until you build it.

## Quick start

You need [uv](https://docs.astral.sh/uv/).

```sh
./check          # run the stages in order and stop at your next one
./check 39       # run one stage
./check 1-38     # run a range
```

The tests use a scripted model on your own machine, so they need no API key, no network access and no money.

To talk to a real model, get a key from [OpenRouter](https://openrouter.ai/keys):

```sh
cp .env.example .env      # then add your key
./your_program.sh -p "What does this project do?"
```

> The agent runs shell commands without asking unless you add rules (stage 25). Try it in a folder you can afford to lose, or in the container (stage 38).

## Which model?

| Model | Price per million tokens | Limits |
| --- | --- | --- |
| `z-ai/glm-5.3:free` (default) | $0 | 20 requests a minute, 50 a day |
| `deepseek/deepseek-v4.1-flash-1214` | from $0.01 in, $0.12 out | needs credit |

One prompt can use several requests, because each tool call needs another. Buying $10 of credit raises the free limit to 1,000 requests a day. Prices were checked on 2026-12-25 and change often: see [openrouter.ai/models](https://openrouter.ai/models). Any OpenAI-compatible endpoint works through `OPENROUTER_BASE_URL`.

## Roadmap

| Stages | You build | Status |
| --- | --- | --- |
| 1-6 | Agent loop with `Read`, `Write` and `bash` | done |
| 7-13 | Skills, slash commands, a forked subagent | done |
| 14-18 | Code intelligence through a language server | done |
| [19-22](roadmap/1-loop.md) | Tool registry, step limit, safer shell, `Edit` | done |
| [23-24](roadmap/2-mcp.md) | An MCP server and an MCP client | done |
| [25-26](roadmap/3-safety.md) | Permissions, workspace limits | done |
| [27-29](roadmap/4-context.md) | Memory, compaction, document search | done |
| [30-32](roadmap/5-planning.md) | Planning, verification, parallel subagents | done |
| [33-34](roadmap/6-evidence.md) | Traces, evals | done |
| [35-38](roadmap/7-production.md) | Model fallback, sessions, HTTP service, container | done |
| [39-40](roadmap/8-web-research.md) | Web search and page reading with Tavily | |
| [41-43](roadmap/9-agent-teams.md) | Agent roles, a reviewer, shared notes | |
| [44-46](roadmap/10-running-for-real.md) | Budgets, crash recovery, background jobs | |

The [concept map](roadmap/concepts.md) links every lesson of the Agentic AI from Scratch course to a stage, or says what to take from reading it.

## Code intelligence (optional)

```sh
uv tool install pyright
```

Then set `LSP_COMMAND=pyright-langserver --stdio` in `.env`. The agent gets go-to-definition and find-references, and sees type errors right after it writes a file.

## Credits

Stages 1-18 follow the [CodeCrafters "Build your own Claude Code"](https://codecrafters.io/challenges/claude-code) challenge. The later stages draw on [Agentic AI from Scratch](https://agentic-ai-from-scratch.vercel.app/). This project is not affiliated with either.
