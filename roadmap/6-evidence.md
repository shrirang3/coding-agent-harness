# Part 6: Evidence (stages 33-34)

## Stage 33: Trace every step

When a run goes wrong, you need to see what happened. Write one JSON object per line to the file named by `HARNESS_TRACE`:

```json
{"type": "llm", "model": "z-ai/glm-5.3:free", "input_tokens": 812, "output_tokens": 40, "duration_ms": 1310}
{"type": "tool", "name": "bash", "duration_ms": 12}
```

```python
def trace(**event):
    if path := os.getenv("HARNESS_TRACE"):
        with open(path, "a") as f:
            f.write(json.dumps(event) + "\n")
```

Call it at the end of `ask_model` and `run_tool`. Measure time with `time.monotonic()`, which never jumps when the clock changes.

**Tests.** One tool call and one answer must give three events: `llm`, `tool`, `llm`.

**Notes**
- Appending a line at a time means the trace survives a crash.
- Log names and sizes rather than contents. Arguments and results can hold secrets.

**Learn more:** [Tracing from Day One](https://agentic-ai-from-scratch.vercel.app/lessons/00-setup-and-tooling/07-tracing-from-day-one/) · [Tracing with OpenTelemetry](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/06-tracing-with-opentelemetry/) · [Audit Logs](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/11-audit-logs/) · [Cost Control at Scale](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/05-cost-control-at-scale/) · [Showing the Work: Step Views](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/02-showing-the-work-step-views/)

## Stage 34: Measure with evals

Did your last prompt change help? One good run proves little. An **eval** is a fixed task with an automatic check, one per line in a file:

```json
{"name": "creates-file", "prompt": "Create hello.txt containing hi", "check": "grep -q hi hello.txt"}
```

Create `app/evals.py`, run as `python -m app.evals evals.jsonl`. For each task, run the agent in a new temporary folder, then run `check` there:

```python
with tempfile.TemporaryDirectory() as folder:
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    subprocess.run([sys.executable, "-P", "-m", "app.main", "-p", task["prompt"]],
                   cwd=folder, env=env, capture_output=True)
    ok = subprocess.run(task["check"], shell=True, cwd=folder).returncode == 0
```

Print `PASS name` or `FAIL name`, then `1/2 passed`. Exit with 1 if anything failed.

**Tests.** One task does the work, and the other only claims to. The second must fail.

**Notes**
- `./check` and evals answer different questions. `./check` uses a scripted model and asks "is my code right?" Evals use a real model and ask "is my agent good?"
- Models vary between runs. Before trusting a comparison, run each task several times.

**Learn more:** [Project Layout for Agent Repos](https://agentic-ai-from-scratch.vercel.app/lessons/00-setup-and-tooling/08-project-layout-for-agent-repos/) · [Why Agent Evals Are Hard](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/01-why-agent-evals-are-hard/) · [Golden Tasks & Datasets](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/02-golden-tasks-datasets/) · [Trajectory Evaluation](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/03-trajectory-evaluation/) · [Tool-Call Accuracy](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/05-tool-call-accuracy/) · [Building an Eval Harness](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/10-building-an-eval-harness/) · [Evals & Traces](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/07-evals-traces/)
