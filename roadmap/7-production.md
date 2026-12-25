# Part 7: Production (stages 35-38)

## Stage 35: Fall back to another model

Free models are often rate limited. The OpenAI SDK already retries brief failures with growing delays. When it gives up, try the model in `OPENROUTER_FALLBACK_MODEL`:

```python
models = [m for m in (MODEL, os.getenv("OPENROUTER_FALLBACK_MODEL")) if m]
for model in models:
    try:
        chat = client.chat.completions.create(model=model, messages=messages, **options)
        break
    except (openai.RateLimitError, openai.InternalServerError, openai.APIConnectionError) as e:
        if model == models[-1]:
            raise
        print(f"{model} failed ({e}), falling back", file=sys.stderr)
```

**Tests.** The first model always returns HTTP 429. The answer must come from the second.

**Notes**
- Catch only temporary errors. A wrong key (401) or a malformed request (400) fails the same way everywhere.
- A free primary with a cheap paid fallback costs almost nothing and rarely stops.

**Learn more:** [API Keys, Providers & Rate Limits](https://agentic-ai-from-scratch.vercel.app/lessons/00-setup-and-tooling/04-api-keys-providers-rate-limits/) · [Model Selection for Agent Work](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/09-model-selection-for-agent-work/) · [Retries, Backoff & Recovery](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/06-retries-backoff-recovery/) · [Model Routing & Fallbacks](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/06-model-routing-fallbacks/) · [Rate Limits & Backpressure](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/09-rate-limits-backpressure/)

## Stage 36: Resume a session

`--session NAME` saves the conversation to `.harness/sessions/NAME.json` and loads it next time. The message list is the agent's entire state, so saving it is enough.

```python
session = pathlib.Path(".harness/sessions") / f"{pathlib.Path(args.session).name}.json"
if session.exists():
    messages = json.loads(session.read_text()) + messages
```

At the end, save everything except system messages, which are rebuilt on every run.

**Tests.** Run one says "I am Ada". Run two, with the same session, must send the earlier messages first.

**Notes**
- `.name` drops any folders, so `--session ../../x` cannot write elsewhere.
- This saves at the end of a run. To survive a crash, save after every step, and on loading add an `interrupted` result for any tool call that has none. Do not rerun it: it may already have happened.

**Learn more:** [Interrupts and Resumption](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/08-interrupts-and-resumption/) · [Durable Execution](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/02-durable-execution/)

## Stage 37: Serve it over HTTP

Let other programs use your agent. Create `app/server.py`, run as `python -m app.server --port 8000`:

```sh
curl localhost:8000/run -H "Authorization: Bearer $HARNESS_SERVER_TOKEN" -d '{"prompt": "hi"}'
{"result": "Hello!"}
```

The standard library's `http.server` is enough. Run the agent as a subprocess, as the evals do, so that a crash cannot take the server down.

Anyone who can reach this can run shell commands on your machine, so:

```python
TOKEN = os.getenv("HARNESS_SERVER_TOKEN") or sys.exit("Set HARNESS_SERVER_TOKEN first")
```

```python
given = self.headers.get("Authorization", "")
if not hmac.compare_digest(given.encode(), f"Bearer {TOKEN}".encode()):
    return self.reply(401, {"error": "bad token"})
```

**Tests.** Without a token configured, the server must refuse to start. A wrong token gets 401. The right one gets 200 and the result.

**Notes**
- Bind to `127.0.0.1`, not `0.0.0.0`.
- Pass the prompt as `f"-p={prompt}"`, so a prompt that starts with `-` is not read as a flag.
- Plain `HTTPServer` handles one request at a time. That is a simple limit on load. Long jobs need a queue: accept, return an id, and let the client poll.

**Learn more:** [From Notebook to Service](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/01-from-notebook-to-service/) · [Queues, Workers & Long Jobs](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/03-queues-workers-long-jobs/) · [Streaming UIs for Agents](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/01-streaming-uis-for-agents/) · [Chat Is Not the Only Interface](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/04-chat-is-not-the-only-interface/) · [Background Agents & Notifications](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/06-background-agents-notifications/)

## Stage 38: Ship it in a container

Stage 26 noted that `bash` can still reach your whole machine. A container fixes that: the agent sees only the folder you mount.

```dockerfile
FROM python:3.14-slim
RUN pip install --no-cache-dir "openai>=2.15.0" && useradd --create-home agent
COPY app /opt/harness/app
ENV PYTHONPATH=/opt/harness
USER agent
WORKDIR /workspace
ENTRYPOINT ["python", "-P", "-m", "app.main"]
```

Add a `.dockerignore` that contains `.env`, `.git` and `.venv`. Then:

```sh
docker build -t harness .
docker run --rm -i --env-file .env -v "$PWD:/workspace" harness -p "What is in this folder?"
```

**Tests.** The Dockerfile must switch to a non-root user, and `.dockerignore` must list `.env`. The tester only reads the files, so build the image yourself once.

**Notes**
- Never `COPY` your key into an image. Pass it when you run.
- The container still has network access, so it can still send data out.

That's the course. Set CI to `./check 1-38` and push.

**Learn more:** [Sandboxing with Containers](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/05-sandboxing-with-containers/) · [Deploying with Docker](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/08-deploying-with-docker/) · [Why Build a Harness](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/01-why-build-a-harness/) · [Ship It: CLI + Docs](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/08-ship-it-cli-docs/)
