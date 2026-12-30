# Course concept map

How the 163 lessons of [Agentic AI from Scratch](https://agentic-ai-from-scratch.vercel.app/) relate to this project. One stage usually teaches several.

- **Stage N**: you build the core idea here. The lesson goes deeper.
- **Read**: worth knowing, but not built here. The note says what to take from it.

## 0. Setup and tooling

| Lesson | Where |
| --- | --- |
| [Your Agent Dev Environment](https://agentic-ai-from-scratch.vercel.app/lessons/00-setup-and-tooling/01-your-agent-dev-environment/) | Stage 2 (done) |
| [Python & TypeScript for Agents](https://agentic-ai-from-scratch.vercel.app/lessons/00-setup-and-tooling/02-python-typescript-for-agents/) | Read: typed messages, and the same patterns in TypeScript |
| [Running Local Models with Ollama](https://agentic-ai-from-scratch.vercel.app/lessons/00-setup-and-tooling/03-running-local-models-with-ollama/) | Read: point `OPENROUTER_BASE_URL` at Ollama to run this harness offline |
| [API Keys, Providers & Rate Limits](https://agentic-ai-from-scratch.vercel.app/lessons/00-setup-and-tooling/04-api-keys-providers-rate-limits/) | [Stage 35](7-production.md) |
| [Calling an LLM over Raw HTTP](https://agentic-ai-from-scratch.vercel.app/lessons/00-setup-and-tooling/05-calling-an-llm-over-raw-http/) | Read: what the SDK sends for you |
| [Streaming Responses with SSE](https://agentic-ai-from-scratch.vercel.app/lessons/00-setup-and-tooling/06-streaming-responses-with-sse/) | Read: how streamed text and tool calls are reassembled |
| [Tracing from Day One](https://agentic-ai-from-scratch.vercel.app/lessons/00-setup-and-tooling/07-tracing-from-day-one/) | [Stage 33](6-evidence.md) |
| [Project Layout for Agent Repos](https://agentic-ai-from-scratch.vercel.app/lessons/00-setup-and-tooling/08-project-layout-for-agent-repos/) | [Stage 34](6-evidence.md) |

## 1. LLM foundations

| Lesson | Where |
| --- | --- |
| [What an LLM Actually Returns](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/01-what-an-llm-actually-returns/) | Read: check the stop reason, because a cut-off reply looks finished |
| [Tokens and the Context Window](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/02-tokens-and-the-context-window/) | [Stage 28](4-context.md) |
| [Sampling: Temperature, Top-p, Determinism](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/03-sampling-temperature-top-p-determinism/) | Read: use low temperature for tool calls; it is still not fully repeatable |
| [Chat Templates and Message Roles](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/04-chat-templates-and-message-roles/) | Stage 1 (done) |
| [System Prompts as Contracts](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/05-system-prompts-as-contracts/) | [Stage 27](4-context.md) |
| [Structured Output & JSON Mode](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/06-structured-output-json-mode/) | [Stage 30](5-planning.md) |
| [Parsing and Validating with Schemas](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/07-parsing-and-validating-with-schemas/) | [Stage 30](5-planning.md) |
| [Token Budgets & Cost Math](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/08-token-budgets-cost-math/) | [Stage 20](1-loop.md) |
| [Model Selection for Agent Work](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/09-model-selection-for-agent-work/) | [Stage 35](7-production.md) |
| [Why Capable Models Still Fail](https://agentic-ai-from-scratch.vercel.app/lessons/01-llm-foundations/10-why-capable-models-still-fail/) | Read: failure modes that come from how models work |

## 2. Tool use

| Lesson | Where |
| --- | --- |
| [Text In, Text Out: The Limit](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/01-text-in-text-out-the-limit/) | Stage 3 (done) |
| [Tool Schemas from First Principles](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/02-tool-schemas-from-first-principles/) | [Stage 19](1-loop.md) |
| [Writing a Tool Dispatcher](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/03-writing-a-tool-dispatcher/) | [Stage 19](1-loop.md) |
| [Parallel Tool Calls](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/04-parallel-tool-calls/) | [Stage 32](5-planning.md) |
| [Tool Errors as Observations](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/05-tool-errors-as-observations/) | [Stage 19](1-loop.md) |
| [Designing Tools Models Can Use](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/06-designing-tools-models-can-use/) | [Stage 19](1-loop.md) |
| [Idempotency and Side Effects](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/07-idempotency-and-side-effects/) | [Stage 22](1-loop.md) |
| [Human Approval Gates](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/08-human-approval-gates/) | [Stage 25](3-safety.md) |
| [Tool Results That Fit the Context](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/09-tool-results-that-fit-the-context/) | [Stage 21](1-loop.md) |
| [Native Function Calling Across Providers](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/10-native-function-calling-across-providers/) | Stage 4 (done) |
| [Testing Tools in Isolation](https://agentic-ai-from-scratch.vercel.app/lessons/02-tool-use/11-testing-tools-in-isolation/) | [Stage 19](1-loop.md) |

## 3. The agent loop

| Lesson | Where |
| --- | --- |
| [The Agent Loop in 120 Lines](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/01-the-agent-loop-in-120-lines/) | [Stage 20](1-loop.md) |
| [ReAct: Reason, Act, Observe](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/02-react-reason-act-observe/) | [Stage 20](1-loop.md) |
| [Stop Conditions & Max Steps](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/03-stop-conditions-max-steps/) | [Stage 20](1-loop.md) |
| [Scratchpads and Thought Traces](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/04-scratchpads-and-thought-traces/) | Read: keep reasoning separate from the answer |
| [Handling Malformed Actions](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/05-handling-malformed-actions/) | [Stage 19](1-loop.md) |
| [Retries, Backoff & Recovery](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/06-retries-backoff-recovery/) | [Stage 35](7-production.md) |
| [Streaming an Agent's Steps](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/07-streaming-an-agent-s-steps/) | Read: turn the loop into a stream of events |
| [Interrupts and Resumption](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/08-interrupts-and-resumption/) | [Stage 36](7-production.md), [Stage 45](10-running-for-real.md) |
| [State Machines for Agents](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/09-state-machines-for-agents/) | Read: use fixed transitions when the path is known |
| [The Loop as a Graph](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/10-the-loop-as-a-graph/) | Read: the loop as nodes and edges, which is LangGraph's model |
| [Cost and Step Budgets](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/11-cost-and-step-budgets/) | [Stage 20](1-loop.md), [Stage 44](10-running-for-real.md) |
| [Debugging a Stuck Loop](https://agentic-ai-from-scratch.vercel.app/lessons/03-the-agent-loop/12-debugging-a-stuck-loop/) | [Stage 20](1-loop.md) |

## 4. Memory and context

| Lesson | Where |
| --- | --- |
| [Context is the Program](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/01-context-is-the-program/) | [Stage 27](4-context.md) |
| [Conversation Buffers & Truncation](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/02-conversation-buffers-truncation/) | [Stage 28](4-context.md) |
| [Summarization Memory](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/03-summarization-memory/) | [Stage 28](4-context.md) |
| [Embeddings from Scratch](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/04-embeddings-from-scratch/) | [Stage 29](4-context.md) |
| [A Vector Store in 80 Lines](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/05-a-vector-store-in-80-lines/) | [Stage 29](4-context.md) |
| [Episodic Memory](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/06-episodic-memory/) | [Stage 27](4-context.md) |
| [Semantic & Procedural Memory](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/07-semantic-procedural-memory/) | [Stage 27](4-context.md) |
| [Memory Writes: What to Keep](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/08-memory-writes-what-to-keep/) | [Stage 27](4-context.md) |
| [Context Compaction](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/09-context-compaction/) | [Stage 28](4-context.md) |
| [Files as Long-Term Memory](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/10-files-as-long-term-memory/) | [Stage 27](4-context.md) |
| [Memory Poisoning & Hygiene](https://agentic-ai-from-scratch.vercel.app/lessons/04-memory-and-context/11-memory-poisoning-hygiene/) | [Stage 27](4-context.md) |

## 5. Retrieval

| Lesson | Where |
| --- | --- |
| [Naive RAG and Where It Breaks](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/01-naive-rag-and-where-it-breaks/) | [Stage 29](4-context.md) |
| [Chunking Strategies](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/02-chunking-strategies/) | [Stage 29](4-context.md) |
| [Hybrid Search: BM25 + Vectors](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/03-hybrid-search-bm25-vectors/) | [Stage 29](4-context.md) |
| [Reranking](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/04-reranking/) | Read: rescore the top results with a slower, better judge |
| [Query Rewriting & Decomposition](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/05-query-rewriting-decomposition/) | Read: rewrite or split a query before searching |
| [Retrieval as a Tool](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/06-retrieval-as-a-tool/) | [Stage 29](4-context.md) |
| [Self-Correcting RAG](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/07-self-correcting-rag/) | Read: check that citations support the answer |
| [Corrective RAG Loops](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/08-corrective-rag-loops/) | Read: grade results, then search again or admit defeat |
| [Graph-Based Retrieval](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/09-graph-based-retrieval/) | Read: follow relations between facts for multi-hop questions |
| [Evaluating Retrieval Quality](https://agentic-ai-from-scratch.vercel.app/lessons/05-agentic-rag/10-evaluating-retrieval-quality/) | [Stage 29](4-context.md) |

## 6. Planning and reasoning

| Lesson | Where |
| --- | --- |
| [Chain-of-Thought for Actions](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/01-chain-of-thought-for-actions/) | [Stage 30](5-planning.md) |
| [Plan-and-Execute](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/02-plan-and-execute/) | [Stage 30](5-planning.md) |
| [Task Decomposition Trees](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/03-task-decomposition-trees/) | [Stage 30](5-planning.md) |
| [Tree of Thoughts Search](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/04-tree-of-thoughts-search/) | Read: search over several candidate steps |
| [Reflection & Self-Critique](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/05-reflection-self-critique/) | [Stage 31](5-planning.md) |
| [Reflexion: Learning from Failures](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/06-reflexion-learning-from-failures/) | [Stage 31](5-planning.md) |
| [Verifiers and Checkers](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/07-verifiers-and-checkers/) | [Stage 31](5-planning.md) |
| [Replanning on Surprise](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/08-replanning-on-surprise/) | [Stage 30](5-planning.md) |
| [Reasoning Models in the Loop](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/09-reasoning-models-in-the-loop/) | Read: send only hard steps to a reasoning model |
| [When Not to Plan](https://agentic-ai-from-scratch.vercel.app/lessons/06-planning-and-reasoning/10-when-not-to-plan/) | [Stage 30](5-planning.md) |

## 7. Model Context Protocol

| Lesson | Where |
| --- | --- |
| [Why MCP Exists](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/01-why-mcp-exists/) | [Stage 23](2-mcp.md) |
| [The Protocol: JSON-RPC over stdio](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/02-the-protocol-json-rpc-over-stdio/) | [Stage 23](2-mcp.md) |
| [Build an MCP Server from Scratch](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/03-build-an-mcp-server-from-scratch/) | [Stage 23](2-mcp.md) |
| [Tools, Resources & Prompts](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/04-tools-resources-prompts/) | [Stage 23](2-mcp.md) |
| [Build an MCP Client](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/05-build-an-mcp-client/) | [Stage 24](2-mcp.md) |
| [Streamable HTTP Transport](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/06-streamable-http-transport/) | Read: the same messages as stage 23, one HTTP POST each |
| [Auth for Remote Servers](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/07-auth-for-remote-servers/) | Read: OAuth for remote servers |
| [Sampling and Elicitation](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/08-sampling-and-elicitation/) | Read: a server can ask the user for input mid-call |
| [Composing Many Servers](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/09-composing-many-servers/) | [Stage 24](2-mcp.md) |
| [Testing MCP Servers](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/10-testing-mcp-servers/) | [Stage 23](2-mcp.md) |
| [MCP Security Pitfalls](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/11-mcp-security-pitfalls/) | [Stage 24](2-mcp.md) |

## 8. Multi-agent systems

| Lesson | Where |
| --- | --- |
| [When One Agent Is Not Enough](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/01-when-one-agent-is-not-enough/) | [Stage 32](5-planning.md) |
| [Orchestrator–Worker](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/02-orchestrator-worker/) | [Stage 32](5-planning.md) |
| [Handoffs Between Agents](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/03-handoffs-between-agents/) | Read: switch the active agent within one conversation |
| [Supervisor Hierarchies](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/04-supervisor-hierarchies/) | Read: supervisors of supervisors, and what the depth costs |
| [Shared Blackboards](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/05-shared-blackboards/) | [Stage 43](9-agent-teams.md) |
| [Debate and Critique](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/06-debate-and-critique/) | [Stage 42](9-agent-teams.md) |
| [Agent-to-Agent (A2A) Protocol](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/07-agent-to-agent-a2a-protocol/) | Read: a standard protocol between agents |
| [Message Passing and Mailboxes](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/08-message-passing-mailboxes/) | [Stage 43](9-agent-teams.md) |
| [Parallel Fan-Out, Fan-In](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/09-parallel-fan-out-fan-in/) | [Stage 32](5-planning.md) |
| [Role Design and Specialization](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/10-role-design-specialization/) | [Stage 41](9-agent-teams.md) |
| [Failure Modes of Swarms](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/11-failure-modes-of-swarms/) | [Stage 32](5-planning.md) |
| [The Cost of Coordination](https://agentic-ai-from-scratch.vercel.app/lessons/08-multi-agent-systems/12-cost-of-coordination/) | [Stage 32](5-planning.md), [Stage 44](10-running-for-real.md) |

## 9. Frameworks

| Lesson | Where |
| --- | --- |
| [The Same Loop, Ten Frameworks](https://agentic-ai-from-scratch.vercel.app/lessons/09-frameworks-and-sdks/01-the-same-loop-ten-frameworks/) | Read: every framework wraps the loop you built |
| [LangGraph: State Graphs](https://agentic-ai-from-scratch.vercel.app/lessons/09-frameworks-and-sdks/02-langgraph-state-graphs/) | Read: graphs with checkpoints |
| [OpenAI Agents SDK](https://agentic-ai-from-scratch.vercel.app/lessons/09-frameworks-and-sdks/03-openai-agents-sdk/) | Read: agents, handoffs and guardrails |
| [Claude Agent SDK](https://agentic-ai-from-scratch.vercel.app/lessons/09-frameworks-and-sdks/04-claude-agent-sdk/) | Read: a full harness as a library; compare it with yours |
| [CrewAI Roles & Crews](https://agentic-ai-from-scratch.vercel.app/lessons/09-frameworks-and-sdks/05-crewai-roles-crews/) | Read: roles, tasks and crews |
| [AutoGen Conversations](https://agentic-ai-from-scratch.vercel.app/lessons/09-frameworks-and-sdks/06-autogen-conversations/) | Read: agents in a shared chat |
| [LlamaIndex Agents](https://agentic-ai-from-scratch.vercel.app/lessons/09-frameworks-and-sdks/07-llamaindex-agents/) | Read: retrieval-first agents |
| [Pydantic AI Typed Agents](https://agentic-ai-from-scratch.vercel.app/lessons/09-frameworks-and-sdks/08-pydantic-ai-typed-agents/) | Read: typed inputs and outputs |
| [Choosing (or Skipping) a Framework](https://agentic-ai-from-scratch.vercel.app/lessons/09-frameworks-and-sdks/09-choosing-or-skipping-a-framework/) | Read: when plain code is enough |
| [Porting Between Frameworks](https://agentic-ai-from-scratch.vercel.app/lessons/09-frameworks-and-sdks/10-porting-between-frameworks/) | Read: keep your logic portable |

## 10. Coding and computer use

| Lesson | Where |
| --- | --- |
| [Anatomy of a Coding Agent](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/01-anatomy-of-a-coding-agent/) | [Stage 22](1-loop.md) |
| [File Read, Edit & Search Tools](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/02-file-read-edit-search-tools/) | [Stage 22](1-loop.md) |
| [Running Code in a Sandbox](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/03-running-code-in-a-sandbox/) | [Stage 21](1-loop.md) |
| [Test-Driven Agent Loops](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/04-test-driven-agent-loops/) | [Stage 31](5-planning.md) |
| [Repository Maps & Context](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/05-repository-maps-context/) | Read: rank files and show the model an outline |
| [Skills and SKILL.md](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/06-skills-and-skill-md/) | Stage 7 (done) |
| [Browser Agents](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/07-browser-agents/) | Read: turn a page into numbered elements |
| [Computer Use: Screenshots to Clicks](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/08-computer-use-screenshots-to-clicks/) | Read: screenshot, act, check again |
| [Terminal Agents](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/09-terminal-agents/) | [Stage 21](1-loop.md) |
| [Long-Horizon Tasks](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/10-long-horizon-tasks/) | [Stage 31](5-planning.md) |
| [Build a Mini Coding Agent](https://agentic-ai-from-scratch.vercel.app/lessons/10-coding-and-computer-use/11-build-a-mini-coding-agent/) | Read: compare it with your finished harness |

## 11. Evaluation and observability

| Lesson | Where |
| --- | --- |
| [Why Agent Evals Are Hard](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/01-why-agent-evals-are-hard/) | [Stage 34](6-evidence.md) |
| [Golden Tasks & Datasets](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/02-golden-tasks-datasets/) | [Stage 34](6-evidence.md) |
| [Trajectory Evaluation](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/03-trajectory-evaluation/) | [Stage 34](6-evidence.md) |
| [LLM-as-Judge, Carefully](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/04-llm-as-judge-carefully/) | Read: measure a judge against human labels before trusting it |
| [Tool-Call Accuracy](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/05-tool-call-accuracy/) | [Stage 34](6-evidence.md) |
| [Tracing with OpenTelemetry](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/06-tracing-with-opentelemetry/) | [Stage 33](6-evidence.md) |
| [Replay and Regression](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/07-replay-and-regression/) | Read: record a run and replay it without a model |
| [Online Metrics & Feedback](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/08-online-metrics-feedback/) | Read: canaries and user feedback |
| [Benchmarks: SWE-bench to τ-bench](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/09-benchmarks-swe-bench-to-tau-bench/) | Read: how to read benchmark claims |
| [Building an Eval Harness](https://agentic-ai-from-scratch.vercel.app/lessons/11-evaluation-and-observability/10-building-an-eval-harness/) | [Stage 34](6-evidence.md) |

## 12. Safety

| Lesson | Where |
| --- | --- |
| [The Agent Threat Model](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/01-the-agent-threat-model/) | [Stage 25](3-safety.md) |
| [Prompt Injection, Direct & Indirect](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/02-prompt-injection-direct-indirect/) | [Stage 25](3-safety.md), [Stage 40](8-web-research.md) |
| [Data Exfiltration Paths](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/03-data-exfiltration-paths/) | [Stage 26](3-safety.md), [Stage 40](8-web-research.md) |
| [Least-Privilege Tools](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/04-least-privilege-tools/) | [Stage 26](3-safety.md), [Stage 41](9-agent-teams.md) |
| [Sandboxing with Containers](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/05-sandboxing-with-containers/) | [Stage 38](7-production.md) |
| [Permission Systems](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/06-permission-systems/) | [Stage 25](3-safety.md) |
| [Input & Output Guardrails](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/07-input-output-guardrails/) | [Stage 40](8-web-research.md) |
| [Secrets and Credentials](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/08-secrets-and-credentials/) | [Stage 21](1-loop.md) |
| [Human-in-the-Loop Design](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/09-human-in-the-loop-design/) | [Stage 25](3-safety.md) |
| [Red-Teaming Your Agent](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/10-red-teaming-your-agent/) | [Stage 26](3-safety.md) |
| [Audit Logs](https://agentic-ai-from-scratch.vercel.app/lessons/12-safety-and-security/11-audit-logs/) | [Stage 33](6-evidence.md) |

## 13. Production

| Lesson | Where |
| --- | --- |
| [From Notebook to Service](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/01-from-notebook-to-service/) | [Stage 37](7-production.md) |
| [Durable Execution](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/02-durable-execution/) | [Stage 36](7-production.md), [Stage 45](10-running-for-real.md) |
| [Queues, Workers & Long Jobs](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/03-queues-workers-long-jobs/) | [Stage 37](7-production.md), [Stage 46](10-running-for-real.md) |
| [Prompt Caching & Latency](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/04-prompt-caching-latency/) | Read: keep the start of the prompt identical, so it is cached |
| [Cost Control at Scale](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/05-cost-control-at-scale/) | [Stage 33](6-evidence.md), [Stage 44](10-running-for-real.md) |
| [Model Routing & Fallbacks](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/06-model-routing-fallbacks/) | [Stage 35](7-production.md) |
| [Versioning Prompts and Tools](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/07-versioning-prompts-and-tools/) | Read: version prompts and tools like code |
| [Deploying with Docker](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/08-deploying-with-docker/) | [Stage 38](7-production.md) |
| [Rate Limits & Backpressure](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/09-rate-limits-backpressure/) | [Stage 35](7-production.md), [Stage 46](10-running-for-real.md) |
| [Incident Playbooks](https://agentic-ai-from-scratch.vercel.app/lessons/13-production-agents/10-incident-playbooks/) | [Stage 46](10-running-for-real.md) |

## 14. Agent UX

| Lesson | Where |
| --- | --- |
| [Streaming UIs for Agents](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/01-streaming-uis-for-agents/) | [Stage 37](7-production.md) |
| [Showing the Work: Step Views](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/02-showing-the-work-step-views/) | [Stage 33](6-evidence.md) |
| [Approvals & Undo](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/03-approvals-undo/) | [Stage 25](3-safety.md) |
| [Chat Is Not the Only Interface](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/04-chat-is-not-the-only-interface/) | [Stage 37](7-production.md) |
| [Voice Agents](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/05-voice-agents/) | Read: latency, turn-taking and interruptions |
| [Background Agents & Notifications](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/06-background-agents-notifications/) | [Stage 37](7-production.md), [Stage 46](10-running-for-real.md) |
| [Generative UI](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/07-generative-ui/) | Read: let the model choose from safe components |
| [Trust and Explainability](https://agentic-ai-from-scratch.vercel.app/lessons/14-agent-ux/08-trust-and-explainability/) | [Stage 39](8-web-research.md) |

## 15. Capstone: your own harness

| Lesson | Where |
| --- | --- |
| [Why Build a Harness](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/01-why-build-a-harness/) | [Stage 38](7-production.md) |
| [The Core Loop & Tool Registry](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/02-the-core-loop-tool-registry/) | [Stage 19](1-loop.md) |
| [Memory & Context Manager](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/03-memory-context-manager/) | [Stage 28](4-context.md) |
| [MCP Client Integration](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/04-mcp-client-integration/) | [Stage 24](2-mcp.md) |
| [Subagents & Delegation](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/05-subagents-delegation/) | [Stage 32](5-planning.md) |
| [Permissions & Sandbox](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/06-permissions-sandbox/) | [Stage 26](3-safety.md) |
| [Evals & Traces](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/07-evals-traces/) | [Stage 34](6-evidence.md) |
| [Ship It: CLI + Docs](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/08-ship-it-cli-docs/) | [Stage 38](7-production.md) |
