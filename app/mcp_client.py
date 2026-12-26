import atexit
import itertools
import json
import os
import subprocess
import sys

META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientCapabilities": {},
}

class MCPServer:
    def __init__(self, config):
        env = {k: os.environ[k] for k in ("PATH", "HOME") if k in os.environ}
        self.ids=itertools.count(1)
        self.process=subprocess.Popen(
            [config["command"], *config.get("args", [])], text=True,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, env={**env, **config.get("env", {})})
        atexit.register(self.process.kill)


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


    def call(self, name, args):
        result = self.request("tools/call", name=name, arguments=args)
        text = "\n".join(c["text"] for c in result["content"] if c["type"] == "text")
        if result.get("isError"):
            raise RuntimeError(text)
        return text

def load_mcp_tools(path=".mcp.json"):
    tools = {}
    if not os.path.isfile(path):
        return tools
    with open(path) as f:
        servers = json.load(f)["mcpServers"]
    for server_name, config in servers.items():
        try:
            server = MCPServer(config)
            for tool in server.request("tools/list")["tools"]:
                name = f"mcp__{server_name}__{tool['name']}"
                schema = {"type": "function", "function": {
                    "name": name, "description": tool.get("description", ""), "parameters": tool["inputSchema"]}}
                tools[name] = (schema, lambda args, ctx, s=server, t=tool["name"]: s.call(t, args))
        except Exception as e:
            print(f"MCP server {server_name} failed: {e}", file=sys.stderr)
    return tools