import json
import sys


VERSION = "2026-07-28"
WORD_COUNT = {
    "name": "word_count",
    "description": "Count the words in a text.",
    "inputSchema": {
        "type": "object",
        "required": ["text"],
        "properties": {"text": {"type": "string", "description": "The text to count."}},
    },
}

def handle(method, params):
    if method == "server/discover":
        return {"supportedVersions": [VERSION], "capabilities": {"tools": {}}, "ttlMs": 0, "cacheScope": "public"}
    if method == "tools/list":
        return {"tools": [WORD_COUNT], "ttlMs": 0, "cacheScope": "public"}
    if method == "tools/call" and params["name"] == "word_count":
        count = len(params["arguments"]["text"].split())
        return {"content": [{"type": "text", "text": str(count)}], "isError": False}
    return None

def main():
    for line in sys.stdin:
        message = json.loads(line)
        if "id" not in message:
            continue #notification: must not be answered

        reply = {"jsonrpc": "2.0", "id": message["id"]}
        result = handle(message["method"], message.get("params", {}))
        if result is None:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        else:
            reply["result"] = {"resultType": "complete", **result}
        print(json.dumps(reply), flush=True)

if __name__ == "__main__":
    main()