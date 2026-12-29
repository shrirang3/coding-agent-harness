import argparse
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOKEN = os.getenv("HARNESS_SERVER_TOKEN") or sys.exit("Set Harness server token first")

def run_agent(prompt):
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    del env["HARNESS_SERVER_TOKEN"]  # the agent's shell must not see it
    return subprocess.run([sys.executable, "-P", "-m", "app.main", f"-p={prompt}"],
                          env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)

class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        given=self.headers.get("Authorization", "")
        if not hmac.compare_digest(given.encode(), f"Bearer {TOKEN}".encode()):
            self.reply(401, {"error": "unauthorized"})
            return
        if self.path != "/run":
            self.reply(404, {"error": "not found"})
            return
        try:
            prompt=json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))["prompt"]
        except (ValueError, KeyError, TypeError):
            self.reply(400, {"error": "invalid request"})
            return

        process=run_agent(prompt)
        if process.returncode != 0:
            self.reply(500, {"error": "agent failed", "output": process.stdout})
            return
        self.reply(200, {"result": process.stdout.strip()})


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8000)
    args = p.parse_args()
    HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()

if __name__ == "__main__":
    main()