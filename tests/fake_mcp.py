"""A toy MCP server (protocol 2026-07-28) for testing your client."""

import json
import sys

VERSION = "2026-07-28"
ECHO = {
    "name": "echo",
    "description": "Echo text back.",
    "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
}


def handle(method, params):
    meta = params.get("_meta", {})
    if (meta.get("io.modelcontextprotocol/protocolVersion") != VERSION
            or "io.modelcontextprotocol/clientCapabilities" not in meta):
        return {"error": {"code": -32602, "message": f"missing or wrong _meta on {method}"}}
    if method == "tools/list":
        return {"result": {"resultType": "complete", "tools": [ECHO], "ttlMs": 0, "cacheScope": "private"}}
    if method == "tools/call" and params["name"] == "echo":
        content = [{"type": "text", "text": "echo: " + params["arguments"]["text"]}]
        return {"result": {"resultType": "complete", "content": content, "isError": False}}
    return {"error": {"code": -32601, "message": "Method not found"}}


for line in sys.stdin:
    message = json.loads(line)
    reply = handle(message["method"], message.get("params", {}))
    print(json.dumps({"jsonrpc": "2.0", "id": message["id"], **reply}), flush=True)
