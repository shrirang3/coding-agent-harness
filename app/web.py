import json
import os
import urllib.request

def tavily(endpoint, body):
    request = urllib.request.Request(f"{os.getenv('TAVILY_BASE_URL', 'https://api.tavily.com')}/{endpoint}",
                                     data=json.dumps(body).encode("utf-8"),
                                     headers={"Authorization": f"Bearer {os.getenv('TAVILY_API_KEY')}",
                                                "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))

def web_search(args, ctx):
    results = tavily("search", {"query":args["query"], "max_results":5})["results"]
    return "\n\n".join(f"{r['title']}\n{r['url']}\n{r['content']}" for r in results) or "No results."
