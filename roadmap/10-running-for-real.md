# Part 10: Running for real (stages 44-46)

In production, things run for a long time without anyone watching. Assume that agents get stuck, machines restart and requests arrive faster than you can answer them.

## Stage 44: Set a budget and fail softly

Two problems with one fix. One subagent that hits the step limit calls `sys.exit` and ends the whole run, including the work of the others. And nothing limits what a run with many subagents costs.

**Step 1.** Replace `sys.exit` in `agent_loop` with an exception of your own:

```python
class Stopped(Exception):
    pass

raise Stopped(f"step limit of {MAX_STEPS} reached")
```

In a subagent, `run_tool` turns it into a tool result, and the main agent can carry on. In the main agent, nothing catches it, so do that at the bottom of the file:

```python
if __name__ == "__main__":
    try:
        main()
    except Stopped as e:
        sys.exit(f"Stopped: {e}")
```

**Step 2.** Count tokens in `ask_model`, which every agent uses:

```python
MAX_TOKENS = int(os.getenv("HARNESS_MAX_TOKENS", "0"))  # 0 means no limit
SPENT = 0
SPENT_LOCK = threading.Lock()
```

```python
# at the start of ask_model
global SPENT
if MAX_TOKENS and SPENT >= MAX_TOKENS:
    raise Stopped(f"token budget of {MAX_TOKENS} used up")

# after the reply
if usage:
    with SPENT_LOCK:
        SPENT += usage.total_tokens
```

**Tests.** The main agent must finish although a subagent hit the step limit. The budget must stop the run with exit code 1 and no traceback, and tokens used by subagents must count.

**Notes**
- `SPENT += n` reads, adds and writes. Two threads can do that at the same moment and lose a number, hence the lock.
- The check happens before a call, so a run can go over by the size of the calls already under way.
- Set a spending limit on your key at OpenRouter as well. That one works even when your code has a bug.

**Learn more:** [Cost and Step Budgets](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/11-cost-and-step-budgets/) · [Cost Control at Scale](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/05-cost-control-at-scale/) · [The Cost of Coordination](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/12-cost-of-coordination/)

## Stage 45: Survive a crash

Stage 36 saves a session when the run ends. A crash after 40 steps loses all 40. Save after every step instead.

**Step 1.** In `main()`, inside `if args.session:`, turn the saving code into a function:

```python
def save():
    session.parent.mkdir(parents=True, exist_ok=True)
    temp = session.with_suffix(".tmp")
    temp.write_text(json.dumps([m for m in messages if m["role"] != "system"], indent=2))
    os.replace(temp, session)
```

Set `save = None` before that `if`, for runs without a session. `os.replace` swaps the file in one step, so a crash while writing cannot leave half a file.

**Step 2.** Give `agent_loop` a `save=None` parameter. Call `save()`, if there is one, in two places: right after the model's reply is added to `messages`, and again after the tool results are added. Pass `save=save` in every `agent_loop` call in `main()`. Subagents do not get it.

**Step 3.** The first save happens *before* the tools run. After a crash, the file can hold a tool call without a result, and providers reject that. Add the missing results when you load:

```python
def close_open_calls(messages):
    answered = {m["tool_call_id"] for m in messages if m["role"] == "tool"}
    fixed = []
    for m in messages:
        fixed.append(m)
        for call in m.get("tool_calls") or []:
            if call["id"] not in answered:
                fixed.append({"role": "tool", "tool_call_id": call["id"],
                              "content": "Interrupted: the program stopped here. This may or may not have happened. Check before trying again."})
    return fixed
```

**Tests.** A command kills the agent halfway. The next run with the same session must know the task, see `interrupted` for that call, and not run the command again. Results of earlier steps must be there.

**Notes**
- Saving before the tools run is the point. Without it, you could not tell that a command had started.
- Never repeat an interrupted call automatically. If it was a payment, you would pay twice. Let the model check first.

**Learn more:** [Durable Execution](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/02-durable-execution/) · [Interrupts and Resumption](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/08-interrupts-and-resumption/)

## Stage 46: Run jobs in the background

`POST /run` keeps the caller waiting until the agent finishes, and connections time out long before a ten-minute research task is done. Take the job, return an id at once, and let the caller ask for the result:

```sh
curl localhost:8000/jobs -H "Authorization: Bearer $HARNESS_SERVER_TOKEN" -d '{"prompt": "..."}'
{"id": "5f3a..."}

curl localhost:8000/jobs/5f3a... -H "Authorization: Bearer $HARNESS_SERVER_TOKEN"
{"status": "done", "result": "..."}
```

**Step 1.** A queue with a maximum size, and one worker that takes jobs from it:

```python
JOBS = {}
QUEUE = queue.Queue(maxsize=int(os.getenv("HARNESS_MAX_QUEUE", "10")))
JOB_TIMEOUT = int(os.getenv("HARNESS_JOB_TIMEOUT", "600"))
AGENT_LOCK = threading.Lock()  # every agent works in the same folder, so run one at a time

def worker():
    while True:
        job_id, prompt = QUEUE.get()
        JOBS[job_id] = {"status": "running"}
        try:
            process = run_agent(prompt, timeout=JOB_TIMEOUT)
            if process.returncode == 0:
                JOBS[job_id] = {"status": "done", "result": process.stdout.strip()}
            else:
                JOBS[job_id] = {"status": "failed", "error": "the agent failed, see the server's log"}
        except Exception as e:
            JOBS[job_id] = {"status": "failed", "error": type(e).__name__}
```

Give `run_agent` a `timeout=None` parameter, pass it on to `subprocess.run`, and put that call inside `with AGENT_LOCK:`.

**Step 2.** Start it in `main()`, and answer each request in its own thread so that one slow `/run` does not block the others:

```python
threading.Thread(target=worker, daemon=True).start()
ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
```

**Step 3.** Accept jobs in `do_POST`:

```python
job_id = uuid.uuid4().hex
JOBS[job_id] = {"status": "queued"}
try:
    QUEUE.put_nowait((job_id, prompt))
except queue.Full:
    del JOBS[job_id]
    return self.reply(429, {"error": "too many jobs, try again later"})
return self.reply(202, {"id": job_id})
```

**Step 4.** Add `do_GET` for `/jobs/<id>`. It needs the same token check, so move that check into its own method.

**Tests.** A job must go from `queued` to `running` to `done` while the server keeps answering. A full queue gives 429, a wrong token 401 and an unknown id 404. Neither a failed job nor a stuck one may stop the next.

**Notes**
- 202 means "accepted, not finished". 429 means "slow down". Saying no early is better than a queue that grows until the server falls over.
- Set the status to `queued` before `put_nowait`. The other way round, the worker could set `running` first, and you would overwrite it.
- Jobs live in memory, so a restart loses them. Real systems keep them in a database.
- The timeout stops the agent, but a command that it started may keep running.

**Learn more:** [Queues, Workers & Long Jobs](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/03-queues-workers-long-jobs/) · [Rate Limits & Backpressure](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/09-rate-limits-backpressure/) · [Background Agents & Notifications](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/06-background-agents-notifications/) · [Incident Playbooks](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/10-incident-playbooks/)

## Put it together

Write three roles: a `researcher`, a `writer` and a `fact-checker`. Then ask a real question:

```sh
HARNESS_MAX_TOKENS=300000 HARNESS_TRACE=trace.jsonl ./your_program.sh --review --session trip \
  -p "Compare three ways to get from Mumbai to Pune on a Friday evening. Research each one in parallel and give a source for every price."
```

Look at the trace. Which agent used the most tokens, and was its part worth it? Then turn the question into an eval (stage 34), so that you notice when a change makes the answer worse.
