"""A stand-in for Tavily on localhost, so web stages need no key, network or credits."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = "tvly-test-secret-key"


class FakeTavily:
    """`pages` maps a URL to its text. `status` makes every request fail with that code."""

    def __init__(self, pages=None, status=200):
        self.requests = []
        fake = self
        pages = pages or {}

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                fake.requests.append((self.path, self.headers.get("Authorization"), body))
                if status != 200:
                    reply = {"detail": {"error": "This request exceeds your plan's set usage limit."}}
                elif self.path == "/search":
                    reply = {"query": body["query"], "results": [
                        {"title": f"Title of {url}", "url": url, "content": text[:200], "score": 0.9}
                        for url, text in pages.items()]}
                else:
                    urls = [body["urls"]] if isinstance(body["urls"], str) else body["urls"]
                    reply = {
                        "results": [{"url": u, "raw_content": pages[u]} for u in urls if u in pages],
                        "failed_results": [{"url": u, "error": "Failed to retrieve content"} for u in urls if u not in pages],
                    }
                data = json.dumps(reply).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.env = {"TAVILY_API_KEY": KEY, "TAVILY_BASE_URL": f"http://127.0.0.1:{self.server.server_port}"}
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
