import argparse
import os
import sys
import json
import glob
import pathlib
import subprocess
import urllib.parse

from openai import OpenAI
from app.lsp_client import LSPClient

# Configuration comes from the environment; your_program.sh loads it from .env.
API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")
MODEL = os.getenv("OPENROUTER_MODEL", default="z-ai/glm-5.3:free")

TOOLS = [
    {
                "type": "function",
                "function": {
                    "name": "Read",
                    "description": "Read and return the contents of a file.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "The path to the file to read."
                            }
                        },
                        "required": ["path"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "Write",
                    "description": "write content to a file.",
                    "parameters": {
                        "type":"object",
                        "required": ["path", "content"],
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "The path to the file to write."
                            },
                            "content": {
                                "type": "string",
                                "description": "The content to write to the file."
                            }
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "bash",
                    "description": "Execute a shell command.",
                    "parameters": {
                        "type": "object",
                        "required": ["command"],
                        "properties": {
                            "command": {
                                "type": "string",
                                "description": "The shell command to execute."
                            }
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "skill",
                    "description": "Load a skill's instructions into the conversation",
                    "parameters": {
                        "type":"object",
                        "required": ["name"],
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "The name of the skill to load."
                            },
                            "arguments": {
                                "type": "string",
                                "description": "Optional arguments to pass to the skill."
                            }
                        }
                    }
                }
            }
]

LSP_TOOLS = [
               {
                    "type": "function",
                    "function": {
                        "name": "LSP",
                        "description": "Code intelligence via a language server. goToDefinition: where a symbol is defined. findReferences: every location that references a symbol, including its declaration. Point at the symbol with filePath and 1-based line and character.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "operation": {"type": "string", "enum": ["goToDefinition", "findReferences"]},
                                "filePath": {
                                    "type": "string",
                                    "description": "Absolute path, or a path relative to the agent's current working directory."
                                },
                                "line": {"type": "integer", "minimum": 1, "description": "1-based line number of the symbol."},
                                "character": {"type": "integer", "minimum": 1, "description": "1-based character offset in UTF-16 code units (same as character count for ASCII)."}
                            },
                            "required": ["operation", "filePath", "line", "character"]
                        }
                    }
                }
]

def load_skill_prompt():
    lines=[]
    for path in sorted(glob.glob(".claude/skills/*/SKILL.md")):
        with open(path) as f:
            text=f.read()
            if not text.startswith("---"):
                continue
            formatter=text.split("---", 2)[1]
            meta={}
            for line in formatter.splitlines():
                if ":" in line:
                    key, value=line.split(":", 1)
                    meta[key.strip()]=value.strip()
            name=os.path.basename(os.path.dirname(path))
            lines.append(f"- {name}: {meta.get('description', '')}")
    if not lines:
        return None
    return (
        "You have access to the following skills:\n\n" + "\n".join(lines) +
        "\n\nIf a skill matches the user's request, call the Skill tool with its name\n"
        "and follow the instructions it returns."
    )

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

DOC_VERSIONS ={}
DIAG_CURSOR=0
SHOWN_DIAGS={}

def agent_loop(client, messages, lsp_client=None):
    while True:
        if lsp_client and messages[-1]["role"]=="tool":
            diag=lsp_poll_diagnostics(lsp_client)
            if diag:
                messages[-1]["content"]+= "\n\n"+diag
        tools=TOOLS + LSP_TOOLS if lsp_client else TOOLS
        chat = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")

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

        if not response.tool_calls:
            return response.content

        if response.content:
            print(response.content, file=sys.stderr)


        for tool in chat.choices[0].message.tool_calls or []:
            try:
                args = json.loads(tool.function.arguments)
                if tool.function.name == "Read":
                    with open(args["path"], "r") as f:
                        content=f.read()
                        print(content, file=sys.stderr)
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool.id,
                            "content": content
                        })
                elif tool.function.name == "Write":
                    with open(args["path"], "w") as f:
                        f.write(args["content"])
                    if lsp_client and os.path.splitext(args["path"])[1] in lsp_client.extension_to_language:
                        lsp_sync_write(lsp_client, args["path"], args["content"])
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool.id,
                        "content": f"Wrote {len(args['content'])} bytes to {args['path']}"
                    })
                elif tool.function.name == "bash":
                    command = args["command"]
                    print(f"Executing command: {command}", file=sys.stderr)
                    result = subprocess.run(
                        command, shell=True, text=True, stdin=subprocess.DEVNULL,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    ).stdout
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool.id,
                        "content": result
                    })
                elif tool.function.name == "skill":
                    content = skill_body(args["name"], args.get("arguments", "").split())
                    if skill_meta(args["name"]).get("context")=="fork":
                        #spawn subagent
                        answer=agent_loop(client, [{"role": "system", "content": content}])
                        content = f"Skill {args['name']} ran in a separate context and returned: {' '.join(answer.split())}"
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool.id,
                        "content": content
                    })
                elif tool.function.name == "LSP":
                    if args["operation"]=="findReferences":
                        result = lsp_find_references(lsp_client, args)
                    else:
                        result = lsp_go_to_definition(lsp_client, args)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool.id,
                        "content": result
                    })
            except Exception as e:
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool.id,
                    "content": f"Error executing {tool.function.name}: {str(e)}"
                })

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

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    tokens=args.p.split(" ")
    names = []
    for tok in tokens:
        if tok.startswith("/") and os.path.isfile(f".claude/skills/{tok[1:]}/SKILL.md"):
            names.append(tok[1:])
        else:
            break
    skill_args=tokens[len(names):]

    if names:
        messages=[{"role": "user", "content": skill_body(n, skill_args)} for n in names]
    else:
        messages=[{"role": "user", "content": args.p}]

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set. Copy .env.example to .env and add your key.")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    skills = load_skill_prompt()
    if skills:
        messages.insert(0, {"role": "system", "content": skills})

    lsp_client = LSPClient.from_environment()

    result = agent_loop(client, messages, lsp_client=lsp_client)
    print(result)

if __name__ == "__main__":
    main()
