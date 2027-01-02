import collections
import json
import math
import os
import pathlib
import re
import signal
import subprocess
import time

from app.lsp_client import lsp_find_references, lsp_go_to_definition, lsp_sync_write
from app.permissions import allowed
from app.skills import skill_body, skill_meta
from app.web import web_search, fetch_page

BASH_TIMEOUT = int(os.getenv("HARNESS_BASH_TIMEOUT", "120"))
MAX_TOOL_OUTPUT = int(os.getenv("HARNESS_MAX_TOOL_OUTPUT", "30000"))

MEMORY = pathlib.Path(".harness/memory.md")

def workspace_path(path):
    root = pathlib.Path.cwd().resolve()
    full = (root / path).resolve()
    if not full.is_relative_to(root):
        raise ValueError(f"{path} is outside the workspace")
    return full

def read_file(args, ctx):
    with open(workspace_path(args["path"]), "r") as f:
        content = f.read()
    return content

def write_file(args, ctx):
    with open(workspace_path(args["path"]), "w") as f:
        f.write(args["content"])
    lsp=ctx["lsp"]
    if lsp and os.path.splitext(args["path"])[1] in lsp.extension_to_language:
        lsp_sync_write(lsp, args["path"], args["content"])
    return f"Wrote {len(args['content'])} bytes to {args['path']}"

def edit_file(args, ctx):
    with open(workspace_path(args["path"]), "r") as f:
        content = f.read()
    count = content.count(args["old_string"])
    if count != 1:
        raise ValueError(f"old_string must match exactly once, found {count} matches")
    content = content.replace(args["old_string"], args["new_string"])
    with open(workspace_path(args["path"]), "w") as f:
        f.write(content)
    lsp=ctx["lsp"]
    if lsp and os.path.splitext(args["path"])[1] in lsp.extension_to_language:
        lsp_sync_write(lsp, args["path"], content)
    return f"Replaced '{args['old_string']}' with '{args['new_string']}' in {args['path']}"

def execute_bash(args, ctx):
    # Commands come from the model, so don't hand them the API key.
    env = {k: v for k, v in os.environ.items() if not k.endswith("_API_KEY")}
    process = subprocess.Popen(args["command"], shell=True, text=True, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True, env=env)
    try:
        output, _ = process.communicate(timeout=BASH_TIMEOUT)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        output, _ = process.communicate()
        return f"{output}\n[timed out after {BASH_TIMEOUT}s]"
    return output if process.returncode == 0 else f"{output}\n[exit code {process.returncode}]"

def run_skill(args, ctx):
    content = skill_body(args["name"], args.get("arguments", "").split())
    if skill_meta(args["name"]).get("context")=="fork":
        #spawn subagent
        answer=ctx["agent_loop"](ctx["client"], [{"role": "system", "content": content}])
        content = f"Skill {args['name']} ran in a separate context and returned: {' '.join(answer.split())}"
    return content

def use_lsp(args, ctx):
    lsp_client=ctx["lsp"]
    if args["operation"]=="findReferences":
        result = lsp_find_references(lsp_client, args)
    else:
        result = lsp_go_to_definition(lsp_client, args)
    return result

def remember(args, ctx):
    MEMORY.parent.mkdir(exist_ok=True)
    with MEMORY.open("a") as f:
        f.write(args["fact"] + "\n")
    return "Saved"

BOARD =[]

def shared_note(args, ctx):
    BOARD.append(args["note"])
    return "Shared"

def read_shared_notes(args, ctx):
    return "\n".join(f"- {note}" for note in BOARD) or "No notes yet."


##rag implementation

def trigrams(text):
    text = " ".join(re.findall(r"\w+", text.lower()))
    return collections.Counter(text[i:i + 3] for i in range(len(text) - 2))

def similarity(a, b):
    shared = sum(a[g] * b[g] for g in a)
    size = math.sqrt(sum(n * n for n in a.values()) * sum(n * n for n in b.values()))
    return shared / size if size else 0


def search_docs(args, ctx):
    query = trigrams(args["query"])
    scored = []
    for path in pathlib.Path("docs").glob("**/*.md"):
        for chunk in path.read_text().split("\n\n"):
            scored.append((similarity(query, trigrams(chunk)), str(path), chunk.strip()))
    best = [hit for hit in sorted(scored, reverse=True)[:3] if hit[0] > 0.1]
    return "\n".join(f"{path}: {chunk}" for _, path, chunk in best) or "No results."


HANDLERS = {"Read": read_file, "Write": write_file, "bash": execute_bash, "skill": run_skill, "LSP": use_lsp, "Edit": edit_file, "Remember": remember, "SearchDocs": search_docs, "WebSearch":web_search, "FetchPage":fetch_page, "ShareNote": shared_note, "ReadNotes": read_shared_notes}

def shorten(text):
    if len(text) <= MAX_TOOL_OUTPUT:
        return text
    half = MAX_TOOL_OUTPUT // 2
    return f"{text[:half]}\n[... {len(text) - 2 * half} characters truncated ...]\n{text[-half:]}"

def trace(**events):
    if path := os.getenv("HARNESS_TRACE"):
        with open(path, "a") as f:
            f.write(json.dumps(events) + "\n")

def run_tool(tool_name, args, ctx):
    if tool_name not in HANDLERS:
        return f"Error: unknown tool {tool_name}. Available: {', '.join(HANDLERS)}"
    started = time.monotonic()
    try:
        args = json.loads(args)
        if not allowed(tool_name, args):
            return "Permission Denied"
        return shorten(HANDLERS[tool_name](args, ctx))
    except Exception as e:
        return f"Error executing {tool_name}: {e}"
    finally:
        trace(type="tool", name=tool_name, duration_ms=round((time.monotonic() - started) * 1000))
