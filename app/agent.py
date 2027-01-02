import concurrent.futures
import json
import os
import sys
import time
import threading
import openai

from app.lsp_client import lsp_poll_diagnostics
from app.schemas import LSP_TOOLS, TOOLS
from app.skills import load_role
from app.tools import HANDLERS, run_tool, trace

MODEL = os.getenv("OPENROUTER_MODEL", default="z-ai/glm-5.3:free")

FALLBACK_MODEL = os.getenv("OPENROUTER_FALLBACK_MODEL")

COMPACT_TOKENS = int(os.getenv("HARNESS_COMPACT_TOKENS", "100000"))

MAX_TOKENS = int(os.getenv("HARNESS_MAX_TOKENS", "0"))  # 0 means no limit
SPENT = 0
SPENT_LOCK = threading.Lock()

class Stopped(Exception):
    pass

def ask_model(client, messages, tools=None):
    global SPENT
    if MAX_TOKENS and SPENT >= MAX_TOKENS:
        raise Stopped(f"token budget of {MAX_TOKENS} used up")
    extra = {"tools": tools} if tools else {}
    started = time.monotonic()
    models = [m for m in (MODEL, FALLBACK_MODEL) if m]
    for model in models:
        try:
            chat = client.chat.completions.create(model=model, messages=messages, **extra)
            break
        except (openai.RateLimitError, openai.InternalServerError, openai.APIConnectionError) as e:
            if model == models[-1]:
                raise
            print(f"[{model} failed: {e}, trying fallback]", file=sys.stderr)


  
    if not chat.choices:
        raise RuntimeError("no choices in response")
    usage = chat.usage
    if usage:
        with SPENT_LOCK:
            SPENT+=usage.total_tokens
    trace(type="llm", model=chat.model,
          input_tokens=usage.prompt_tokens if usage else 0,
          output_tokens=usage.completion_tokens if usage else 0,
          duration_ms=round((time.monotonic() - started) * 1000))
    return chat

def compact(client, messages):
    requests = "Summarize the work so far: decisions, file names, results and what is left to do."
    summary=ask_model(client, messages + [{"role": "user", "content": requests}]).choices[0].message.content
    if not summary:
        return  # keep the history rather than replace it with nothing
    system = [m for m in messages if m["role"]=="system"]
    task = next((m["content"] for m in messages if m["role"] == "user"), "") #first user msg kept word for word
    messages[:] = system + [{"role": "user", "content": f"{task}\n\nProgress so far:\n{summary}"}]
    print("[compacted history]", file=sys.stderr)


def agent_loop(client, messages, lsp_client=None, tools=None, save=None):

    MAX_STEPS = int(os.getenv("HARNESS_MAX_STEPS", "50"))

    for _ in range(MAX_STEPS):
        if lsp_client and messages[-1]["role"]=="tool":
            diag=lsp_poll_diagnostics(lsp_client)
            if diag:
                messages[-1]["content"]+= "\n\n"+diag
        if tools is None:
            tools=TOOLS + LSP_TOOLS if lsp_client else TOOLS
        chat = ask_model(client, messages, tools=tools)

        response=chat.choices[0].message
        messages_dict={"role": response.role, "content": response.content}
        if response.tool_calls:
            messages_dict["tool_calls"] = [{
                "id": tool.id,
                "type": tool.type,
                "function": {
                    "name": tool.function.name,
                    "arguments": tool.function.arguments  # raw JSON string, as the API expects
                }
            } for tool in response.tool_calls
            ]
        messages.append(messages_dict)
        if save:
            save()

        if not response.tool_calls:
            return response.content

        if response.content:
            print(response.content, file=sys.stderr)


        ctx={"lsp": lsp_client, "client": client, "agent_loop": agent_loop}
        # Run every call first, then save the results in order.
        offered = {t["function"]["name"] for t in tools}
        def run(tool):
            if tool.function.name not in offered:
                return f"Error: unknown tool {tool.function.name} is not available to this agent. Available: {', '.join(offered)}"
            return run_tool(tool.function.name, tool.function.arguments, ctx)

        calls = response.tool_calls
        if all(t.function.name == "Agent" for t in calls):
            #run subagents in parellel
            with concurrent.futures.ThreadPoolExecutor(4) as pool:
                results = list(pool.map(run, calls))
        else:
            results = [run(tool) for tool in calls]

        for tool, result in zip(calls, results):
            messages.append({
                "role": "tool",
                "tool_call_id": tool.id,
                "content": result
            })
        if save:
            save()
        # we check and compact after execting all current tool calls
        if chat.usage and chat.usage.prompt_tokens > COMPACT_TOKENS:
            compact(client, messages)
    raise Stopped(f"step limit of {MAX_STEPS} reached")

# Without Agent in its tools, a subagent isn't offered a way to start more subagent
def delegate(args, ctx):
    tools = [t for t in TOOLS if t["function"]["name"] != "Agent"]
    messages=[{"role": "user", "content": args["prompt"]}]
    if args.get("role"):
        meta, body = load_role(args["role"])
        names = [name.strip() for name in meta["tools"].split(",")]
        tools = [t for t in tools if t["function"]["name"] in names]
        messages.insert(0, {"role": "system", "content": body})
    return agent_loop(ctx["client"], messages, tools=tools)
HANDLERS["Agent"] = delegate

def make_plan(client, messages):
    request = 'Plan this task. Reply only with JSON: {"steps": ["...", "..."]}'
    reply=ask_model(client, messages + [{"role": "user", "content": request}]).choices[0].message.content
    return json.loads(reply[reply.index("{"):reply.rindex("}") + 1])["steps"]

REVIEW_TOOLS = ("Read", "SearchDocs", "WebSearch", "FetchPage")

def review(client, task, answer):
    tools = [t for t in TOOLS if t["function"]["name"] in REVIEW_TOOLS]
    prompt = (f"Task:\n{task}\n\nAnswer from another agent:\n{answer}\n\n"
              "Check it. Open the files or pages yourself instead of trusting the answer. "
              "If it is right and complete, reply only APPROVED. Otherwise list the problems.")
    return agent_loop(client, [{"role": "user", "content": prompt}], tools=tools) or ""
