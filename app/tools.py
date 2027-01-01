import fnmatch
import os
import pathlib
import subprocess
import sys
import time
import urllib.parse
import json
import signal
import collections
import math
import re

from app.web import web_search, fetch_page

DOC_VERSIONS ={}
DIAG_CURSOR=0
SHOWN_DIAGS={}

BASH_TIMEOUT = int(os.getenv("HARNESS_BASH_TIMEOUT", "120"))
MAX_TOOL_OUTPUT = int(os.getenv("HARNESS_MAX_TOOL_OUTPUT", "30000"))

MEMORY = pathlib.Path(".harness/memory.md")

def lsp_open(lsp_client, file_path):
    path=os.path.abspath(file_path)
    uri=pathlib.Path(path).as_uri()

    if uri not in DOC_VERSIONS:
        with open(path) as f:
            text=f.read()
            lsp_client.notify("textDocument/didOpen",{
            "textDocument": {
            "uri": uri,
            "languageId": lsp_client.extension_to_language.get(os.path.splitext(path)[1]),
            "version": 1,
            "text": text
            }
        })
        DOC_VERSIONS[uri] = 1
    return uri

def lsp_sync_write(lsp_client, file_path, text):
    uri=pathlib.Path(os.path.abspath(file_path)).as_uri()
    if uri in DOC_VERSIONS:
        DOC_VERSIONS[uri] += 1
        lsp_client.notify("textDocument/didChange", {
            "textDocument": {
                "uri": uri,
                "version": DOC_VERSIONS[uri]
            },
            "contentChanges" : [
                {
                    "text": text
                }
            ]
        })
    else:
        lsp_open(lsp_client, file_path)

def lsp_go_to_definition(lsp_client, args):
    uri=lsp_open(lsp_client, args["filePath"])
    result=lsp_client.request("textDocument/definition",{
        "textDocument": {"uri": uri},
        "position": {"line": args["line"]-1, "character": args["character"]-1}
    })

    if isinstance(result, dict) and "result" in result:
        result=result["result"]
    if not result:
        return "No definition found."
    if isinstance(result, list):
        result=result[0]


    def_path = urllib.parse.unquote(urllib.parse.urlparse(result["uri"]).path)
    start = result["range"]["start"]
    return f"Defined in {os.path.relpath(def_path)}:{start['line'] + 1}:{start['character'] + 1}"

def lsp_find_references(lsp_client, args):
    uri=lsp_open(lsp_client, args["filePath"])
    result=lsp_client.request("textDocument/references",{
        "textDocument": {"uri": uri},
        "position": {"line": args["line"]-1, "character": args["character"]-1},
        "context": {"includeDeclaration": True}
    })

    if isinstance(result, dict) and "result" in result:
        result=result["result"]
    if not result:
        return "No references found"

    by_file={}
    for loc in result:
        file_path = os.path.relpath(urllib.parse.unquote(urllib.parse.urlparse(loc["uri"]).path))
        start = loc["range"]["start"]
        by_file.setdefault(file_path, []).append(f"  Line {start['line'] + 1}:{start['character'] + 1}")
    out=[f"Found {len(result)} references across {len(by_file)} files:"]
    for path, lines in by_file.items():
        out += ["", f"{path}:"] + lines
    return "\n".join(out)

def lsp_poll_diagnostics(lsp_client):
    global DIAG_CURSOR
    r=lsp_client.notifications(after=DIAG_CURSOR, timeout_ms=0)
    DIAG_CURSOR=r["cursor"]

    #keeping latest cuurent report per file
    latest={}
    for n in r["notifications"]:
        if n.get("method")!="textDocument/publishDiagnostics":
            continue
        p=n["params"]
        version=p.get("version")
        if version is not None and version != DOC_VERSIONS.get(p["uri"]):
            continue
        latest[p["uri"]]=p["diagnostics"]

    #diff each files report against what the model already saw
    new={}
    for uri, diags in latest.items():
        current=set()
        for d in diags:
            s=d["range"]["start"]
            current.add((s["line"]+1, s["character"]+1, d["message"]))
        fresh = current - SHOWN_DIAGS.get(uri, set())
        SHOWN_DIAGS[uri] = current
        if fresh:
            path=os.path.relpath(urllib.parse.unquote(urllib.parse.urlparse(uri).path))
            new[path]=sorted(fresh)

    # format
    if not new:
        return ""
    out=["<new-diagnostics>The following new diagnostic issues were detected:"]

    for path, issues in new.items():
        out+=["", f"{path}:"] + [f"  [Line {l}:{c}] {m}" for l, c, m in issues]

    return "\n".join(out) + "</new-diagnostics>"



def skill_meta(name):
    with open(f".claude/skills/{name}/SKILL.md") as f:
        frontmatter = f.read().split("---", 2)[1]
    meta = {}
    for line in frontmatter.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    return meta


def skill_body(name, skill_args):
    folder = f".claude/skills/{name}"
    with open(f".claude/skills/{name}/SKILL.md") as f:
        body = f.read().split("---", 2)[2].strip()  # everything after frontmatter
    for i, arg in enumerate(skill_args):
        body = body.replace(f"$ARGUMENTS[{i}]", arg)
        body = body.replace(f"${i}", arg)
    header=(f"Skill: {name} (located at {folder})\n"
                "Paths in the instruction below are relative to that folder.")
    body = body.replace("$ARGUMENTS", " ".join(skill_args))
    return f"{header}\n\n{body}"


################## older imports  ####################################


####### tool functions start ###########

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

def load_rules(path=".harness/settings.json"):
    if not os.path.isfile(path):
        return {}
    with open(path) as f:
        return json.load(f)

RULES = load_rules()

def matches(rule, name, args):
    tool, _, pattern = rule.partition("(")
    target = args.get("command") or args.get("path") or ""
    return fnmatch.fnmatchcase(name, tool) and (not pattern or fnmatch.fnmatchcase(target, pattern[:-1]))

def allowed(name, args):
    if any(matches(rule, name, args) for rule in RULES.get("deny", [])):
        return False
    if any(matches(rule, name, args) for rule in RULES.get("ask", [])):
        print(f"Allow {name} {json.dumps(args)}? [y/N] ", end="", file=sys.stderr, flush=True)
        return sys.stdin.readline().strip().lower() == "y"
    return True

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