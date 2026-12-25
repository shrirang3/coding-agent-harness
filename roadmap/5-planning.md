# Part 5: Plan, verify, delegate (stages 30-32)

## Stage 30: Plan before acting

For a larger task, ask for a plan first. Making the plan JSON means your code, not the model, controls what happens next.

Add a `--plan` flag:

**Step 1.** Ask without offering tools, so planning cannot change anything:

```python
request = 'Plan this task. Reply only with JSON: {"steps": ["...", "..."]}'
reply = ask_model(client, messages + [{"role": "user", "content": request}]).choices[0].message.content
steps = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])["steps"]
```

Models often wrap JSON in prose or code fences. Slicing from the first `{` to the last `}` handles both.

**Step 2.** Run the agent loop once per step, on the same `messages`:

```python
messages.append({"role": "user", "content": f"Step {number} of {len(steps)}: {step}"})
```

**Tests.** The model returns a two-step plan. Each step must be sent in order, with the goal and earlier results still in the history. Only the last answer goes to stdout.

**Go further.** If the JSON is invalid, send the error back and ask once more.

**Learn more:** [Structured Output & JSON Mode](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/06-structured-output-json-mode/) · [Parsing and Validating with Schemas](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/07-parsing-and-validating-with-schemas/) · [Chain-of-Thought for Actions](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/01-chain-of-thought-for-actions/) · [Plan-and-Execute](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/02-plan-and-execute/) · [Task Decomposition Trees](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/03-task-decomposition-trees/) · [Replanning on Surprise](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/08-replanning-on-surprise/) · [When Not to Plan](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/10-when-not-to-plan/)

## Stage 31: Verify the result

Models say "done" when they are not. So don't ask the model: run a check.

`--verify "pytest -q"` runs the command after the final answer. If it fails, its output goes back as a new user message and the agent continues.

```python
for attempt in range(3):
    check = subprocess.run(args.verify, shell=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if check.returncode == 0:
        break
    if attempt == 2:
        sys.exit("Stopped: the check still fails after 3 rounds")
    messages.append({"role": "user", "content": f"The check `{args.verify}` failed:\n{shorten(check.stdout)}"})
    result = agent_loop(client, messages, lsp_client=lsp_client)
```

**Tests.** The model claims success without doing anything. It must see the check's output, fix the problem, and only then exit with 0. If the check never passes, stop after 3 answers with code 1.

**Notes**
- This is the most valuable stage for coding tasks. It turns "looks right" into "passes".
- An agent can cheat by editing the tests. Deny writes to them with stage 25.

**Learn more:** [Reflection & Self-Critique](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/05-reflection-self-critique/) · [Reflexion: Learning from Failures](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/06-reflexion-learning-from-failures/) · [Verifiers and Checkers](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/07-verifiers-and-checkers/) · [Test-Driven Agent Loops](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/04-test-driven-agent-loops/) · [Long-Horizon Tasks](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/10-long-horizon-tasks/)

## Stage 32: Delegate to parallel subagents

Stage 13 already ran a skill in a separate context. Generalise it: an `Agent` tool with a `prompt`. Each subagent starts with a clean history, and only its answer returns, so the parent's context stays small.

**Step 1.** Run a nested loop without the `Agent` tool, so subagents cannot spawn more subagents. Give `agent_loop` an optional `tools` parameter for this.

```python
def delegate(args, ctx):
    return agent_loop(ctx["client"], [{"role": "user", "content": args["prompt"]}], tools=[t for t in TOOLS if t["function"]["name"] != "Agent"])
```

**Step 2.** When every call in a turn is an `Agent` call, run them at the same time. `pool.map` returns results in the original order.

```python
if all(t.function.name == "Agent" for t in calls):
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run, calls))
else:
    results = [run(t) for t in calls]
```

**Tests.** The model starts two subagents in one turn. The fake model answers neither until both have asked, so running them one by one fails.

**Notes**
- Other tools stay sequential, because a `Write` followed by a `bash` depends on the order.
- `sys.exit` in a subagent's step limit would end the whole program. Raise an exception there if you want the parent to carry on.
- Subagents cost extra calls. Use them for independent work, not for every task.

**Learn more:** [Parallel Tool Calls](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/04-parallel-tool-calls/) · [When One Agent Is Not Enough](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/01-when-one-agent-is-not-enough/) · [Orchestrator–Worker](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/02-orchestrator-worker/) · [Parallel Fan-Out, Fan-In](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/09-parallel-fan-out-fan-in/) · [Failure Modes of Swarms](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/11-failure-modes-of-swarms/) · [The Cost of Coordination](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/12-cost-of-coordination/) · [Subagents & Delegation](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/05-subagents-delegation/)
