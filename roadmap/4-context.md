# Part 4: Context and memory (stages 27-29)

The model knows only what is in its context window. "Memory" always means putting something back into that window.

## Stage 27: Remember across runs

Two files, two purposes:

- `AGENTS.md`: instructions a **person** wrote for this project.
- `.harness/memory.md`: facts the **agent** saved with a new `Remember` tool.

**Step 1.** Add a `Remember` tool with one argument, `fact`, that appends a line to the memory file.

```python
def remember(args, ctx):
    MEMORY.parent.mkdir(exist_ok=True)
    with MEMORY.open("a") as f:
        f.write(f"- {args['fact']}\n")
    return "Saved."
```

**Step 2.** Join the skills list and both files into a single system message:

```python
notes = [load_skill_prompt()]
for path in (pathlib.Path("AGENTS.md"), MEMORY):
    if path.exists():
        notes.append(f"# {path}\n{path.read_text()}")
```

**Tests.** One run saves a fact. The next run's system message must contain that fact and the text of `AGENTS.md`.

**Notes**
- Tell the model *what* to keep in the tool's description: durable facts, no secrets, no guesses.
- Memory makes prompt injection persistent. If a web page convinces the agent to remember something, every later run believes it. The file is plain text so that you can review it.

**Learn more:** [System Prompts as Contracts](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/05-system-prompts-as-contracts/) · [Context is the Program](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/01-context-is-the-program/) · [Episodic Memory](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/06-episodic-memory/) · [Semantic & Procedural Memory](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/07-semantic-procedural-memory/) · [Memory Writes: What to Keep](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/08-memory-writes-what-to-keep/) · [Files as Long-Term Memory](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/10-files-as-long-term-memory/) · [Memory Poisoning & Hygiene](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/11-memory-poisoning-hygiene/)

## Stage 28: Compact a long conversation

A long run eventually fills the window. **Compaction** replaces old history with a summary the model writes itself.

Each response says how large the request was, in `chat.usage.prompt_tokens`. When that passes `HARNESS_COMPACT_TOKENS` (default 100000), compact after answering the tool calls:

```python
def compact(client, messages):
    request = "Summarise the work so far: decisions, file names, results and what is left to do."
    summary = ask_model(client, messages + [{"role": "user", "content": request}]).choices[0].message.content
    system = [m for m in messages if m["role"] == "system"]
    task = next((m["content"] for m in messages if m["role"] == "user"), "")
    messages[:] = system + [{"role": "user", "content": f"{task}\n\nProgress so far:\n{summary}"}]
```

`ask_model` is a small helper you extract around `client.chat.completions.create`. Leave `tools` out when there are none. Stages 30, 33 and 35 reuse it.

**Tests.** After a request that reports 5000 tokens, the next request must ask for a summary *without* offering tools. The one after it must contain the summary, the original task and `AGENTS.md`, but not the bulky file.

**Notes**
- `messages[:] = ...` changes the list in place, so the caller sees it too.
- Never keep a tool result without the call that requested it. Replacing everything after the system message avoids that problem.

**Learn more:** [Tokens and the Context Window](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/02-tokens-and-the-context-window/) · [Conversation Buffers & Truncation](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/02-conversation-buffers-truncation/) · [Summarization Memory](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/03-summarization-memory/) · [Context Compaction](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/09-context-compaction/) · [Memory & Context Manager](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/03-memory-context-manager/)

## Stage 29: Search your documents

Retrieval-augmented generation (RAG) means finding the relevant text and putting it in the context. Here, search is a **tool**: the model decides when to look something up.

You need a way to score how similar two texts are. Real systems use embedding models. The same idea works with counted letter triples, needs no dependencies, and tolerates typos.

**Step 1.** Turn text into a vector: `"tag"` and `"tags"` share most of their triples.

```python
def trigrams(text):
    text = " ".join(re.findall(r"\w+", text.lower()))
    return collections.Counter(text[i:i + 3] for i in range(len(text) - 2))
```

**Step 2.** Compare vectors with cosine similarity: 1 means the same direction, 0 means nothing shared.

```python
def similarity(a, b):
    shared = sum(a[g] * b[g] for g in a)
    size = math.sqrt(sum(n * n for n in a.values()) * sum(n * n for n in b.values()))
    return shared / size if size else 0
```

**Step 3.** Add a `SearchDocs` tool with a `query`. Split every `docs/**/*.md` file on blank lines, score each chunk, and return the best three as `path: text`.

```python
best = [hit for hit in sorted(scored, reverse=True)[:3] if hit[0] > 0.1]
return "\n".join(f"{path}: {chunk}" for _, path, chunk in best) or "No results."
```

**Tests.** Three documents and three queries: an error code, a different form of a word, and a typo. The right file must be on the first line. A nonsense query must return `No results`.

**Notes**
- The threshold matters. Without it, search always returns *something*, and the model will treat it as relevant.
- Synonyms fail here: "car" will not find "automobile". That is what embedding models add.

**Learn more:** [Embeddings from Scratch](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/04-embeddings-from-scratch/) · [A Vector Store in 80 Lines](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/05-a-vector-store-in-80-lines/) · [Naive RAG and Where It Breaks](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/01-naive-rag-and-where-it-breaks/) · [Chunking Strategies](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/02-chunking-strategies/) · [Hybrid Search: BM25 + Vectors](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/03-hybrid-search-bm25-vectors/) · [Retrieval as a Tool](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/06-retrieval-as-a-tool/) · [Evaluating Retrieval Quality](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/10-evaluating-retrieval-quality/)
