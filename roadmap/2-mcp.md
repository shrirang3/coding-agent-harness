# Part 2: Model Context Protocol (stages 23-24)

Every tool so far lives inside your program. MCP lets any program offer tools to any agent. You will build both sides.

> These stages use protocol revision **2026-07-28**. Many tutorials still show an `initialize` handshake. That revision removed it: every request now carries its own protocol version, and servers keep no session.

## Stage 23: Write an MCP server

A stdio MCP server is a program that reads one JSON message per line from stdin and writes one JSON message per line to stdout. The messages are [JSON-RPC 2.0](https://www.jsonrpc.org/specification).

A request looks like this (on one line in reality):

```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
  "name": "word_count", "arguments": {"text": "one two"},
  "_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientCapabilities": {}}}}
```

And the reply:

```json
{"jsonrpc": "2.0", "id": 1, "result": {"resultType": "complete",
  "content": [{"type": "text", "text": "2"}], "isError": false}}
```

Create `app/mcp_server.py` with one tool, `word_count`.

**Step 1.** Answer three methods:

```python
def handle(method, params):
    if method == "server/discover":
        return {"supportedVersions": [VERSION], "capabilities": {"tools": {}}, "ttlMs": 0, "cacheScope": "public"}
    if method == "tools/list":
        return {"tools": [WORD_COUNT], "ttlMs": 0, "cacheScope": "public"}
    if method == "tools/call" and params["name"] == "word_count":
        count = len(params["arguments"]["text"].split())
        return {"content": [{"type": "text", "text": str(count)}], "isError": False}
    return None
```

`WORD_COUNT` is a dictionary with `name`, `description` and `inputSchema`. The schema is the same JSON Schema you put in `parameters`.

**Step 2.** Loop over stdin, copy the request's `id` into the reply, and flush:

```python
for line in sys.stdin:
    message = json.loads(line)
    if "id" not in message:
        continue
    result = handle(message["method"], message.get("params", {}))
```

Add `"resultType": "complete"` to every result. For an unknown method, reply with `"error": {"code": -32601, "message": "Method not found"}` instead of a `result`.

**Tests.** The tester sends `server/discover`, `tools/list`, `tools/call` and an unknown method, then closes stdin. Your server must answer all four in order and exit.

**Notes**
- Never `print` a log line to stdout: it corrupts the protocol. Use stderr.
- A message without an `id` is a notification and must not be answered.
- A complete server also rejects requests with a missing or unsupported `_meta` version. See the [specification](https://modelcontextprotocol.io/specification/2026-07-28/basic/index).

**Learn more:** [Why MCP Exists](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/01-why-mcp-exists/) · [The Protocol: JSON-RPC over stdio](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/02-the-protocol-json-rpc-over-stdio/) · [Build an MCP Server from Scratch](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/03-build-an-mcp-server-from-scratch/) · [Tools, Resources & Prompts](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/04-tools-resources-prompts/) · [Testing MCP Servers](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/10-testing-mcp-servers/)

## Stage 24: Write an MCP client

Now the other side: read a config file, start each server, and give its tools to the model.

```json
{"mcpServers": {"demo": {"command": "python", "args": ["-m", "app.mcp_server"]}}}
```

Create `app/mcp_client.py`.

**Step 1.** Start the server and exchange messages. Skip any line whose `id` is not yours, since servers may send notifications in between.

```python
def request(self, method, **params):
    id = next(self.ids)
    message = {"jsonrpc": "2.0", "id": id, "method": method, "params": {**params, "_meta": META}}
    self.process.stdin.write(json.dumps(message) + "\n")
    self.process.stdin.flush()
    for line in self.process.stdout:
        reply = json.loads(line)
        if reply.get("id") == id:
            if "error" in reply:
                raise RuntimeError(reply["error"]["message"])
            return reply["result"]
    raise RuntimeError("the server closed the connection")
```

**Step 2.** Translate each tool into the model's format and register it as `mcp__<server>__<tool>`, so that two servers can both have a `search`:

```python
for tool in server.request("tools/list")["tools"]:
    name = f"mcp__{server_name}__{tool['name']}"
    schema = {"type": "function", "function": {
        "name": name, "description": tool.get("description", ""), "parameters": tool["inputSchema"]}}
    tools[name] = (schema, lambda args, ctx, s=server, t=tool["name"]: s.call(t, args))
```

The `s=server, t=tool["name"]` defaults matter. Without them, every lambda would use the loop's *last* server and tool.

**Step 3.** Before the loop starts, add them to `TOOLS` and `HANDLERS`. This is where stage 19 pays off.

**Step 4.** Wrap each server's startup in `try/except`, print the problem to stderr, and carry on with the others.

**Tests.** A toy server (`tests/fake_mcp.py`) must have its `echo` tool offered as `mcp__demo__echo` and called. A second run adds one server that doesn't exist and one that crashes. The agent must still work.

**Notes**
- Give servers a minimal environment (`PATH`, `HOME` and their own `env`), so that a third-party server never sees your API key.
- Kill the process at exit with `atexit.register`.
- A server that hangs will hang you too. Adding a timeout with a reader thread is a good exercise.

**Learn more:** [Build an MCP Client](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/05-build-an-mcp-client/) · [Composing Many Servers](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/09-composing-many-servers/) · [MCP Security Pitfalls](https://agentic-ai-from-scratch.vercel.app/lessons/07-model-context-protocol/11-mcp-security-pitfalls/) · [MCP Client Integration](https://agentic-ai-from-scratch.vercel.app/lessons/15-capstone-agent-harness/04-mcp-client-integration/)
