import argparse
import json
import os
import subprocess
import sys
import glob
import pathlib
import concurrent.futures
import time

from openai import OpenAI
import openai
from app.lsp_client import LSPClient
from app.tools import lsp_poll_diagnostics, run_tool, shorten, skill_body, HANDLERS, MEMORY, trace
from app.mcp_client import load_mcp_tools

# Configuration comes from the environment; your_program.sh loads it from .env.
API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")
MODEL = os.getenv("OPENROUTER_MODEL", default="z-ai/glm-5.3:free")

FALLBACK_MODEL = os.getenv("OPENROUTER_FALLBACK_MODEL")

COMPACT_TOKENS = int(os.getenv("HARNESS_COMPACT_TOKENS", "100000"))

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
            },
            {
                "type": "function",
                "function": {
                    "name": "Edit",
                    "description": "Replace text in a file. old_string must match exactly once.",
                    "parameters": {
                        "type": "object",
                        "required": ["path", "old_string", "new_string"],
                        "properties": {
                            "path": {"type": "string"},
                            "old_string": {"type": "string"},
                            "new_string": {"type": "string"},
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "Remember",
                    "description": "Save a durable fact about this project for future runs, such as how to run the tests. Do not save secrets, guesses, or details that only matter to the current task.",
                    "parameters": {
                        "type": "object",
                        "required": ["fact"],
                        "properties": {"fact": {"type": "string", "description": "One short, self-contained fact."}},
                    },
                },
            },

            {
                "type": "function",
                "function": {
                    "name": "SearchDocs",
                    "description": "Search the project's documentation in docs/ and return the most relevant passages. Use it before answering questions about how the project works.",
                    "parameters": {
                        "type": "object",
                        "required": ["query"],
                        "properties": {"query": {"type": "string", "description": "What to look for, in a few words."}},
                    },
                },
            },
            {       "type": "function",
                    "function": {
                        "name": "Agent",
                        "description": "Give an independent task to a subagent with a clean history. It sees only the prompt, and only its final answer comes back. Call it several times in one turn to run tasks in parallel.",
                        "parameters": {
                            "type": "object",
                            "required": ["prompt"],
                            "properties": {
                                "prompt": {"type": "string", "description": "The full task, with every detail the subagent needs."},
                                "role": {"type": "string", "description": "Optional. A role from the list in the system message. It sets the subagent's instructions and tools."}
                                },
                        },
                    },
            },


            {
                    "type": "function",
                    "function": {
                        "name": "WebSearch",
                        "description": "Search the web. Use it for recent events, current versions or prices, and facts you are not sure about. Cite the URLs you use.",
                        "parameters": {
                            "type": "object",
                            "required": ["query"],
                            "properties": {"query": {"type": "string", "description": "What to search for, in a few words."}},
                        },
                    },
                },

                {
                    "type": "function",
                    "function": {
                        "name": "FetchPage",
                        "description": "Read the full text of one web page. Use it when a search result looks right but its snippet is not enough.",
                        "parameters": {
                            "type": "object",
                            "required": ["url"],
                            "properties": {"url": {"type": "string", "description": "The full URL, starting with https://."}},
                        },
                    },
                },
                {
                    "type": "function",
                    "function": {
                        "name": "ShareNote",
                        "description": "Share a finding with the other agents working on this task. Use it for facts that change their work, in one or two sentences.",
                        "parameters": {
                            "type": "object",
                            "required": ["note"],
                            "properties": {"note": {"type": "string", "description": "One short, self-contained finding."}},
                        },
                    },
                },
                {
                    "type": "function",
                    "function": {
                        "name": "ReadNotes",
                        "description": "Read the findings other agents have shared. Use it before you start a task and again before your final answer.",
                        "parameters": {"type": "object", "properties": {}},
                    },
                },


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
        "\n\nIf a skill matches the user's request, call the skill tool with its name\n"
        "and follow the instructions it returns."
    )
ROLES = pathlib.Path(".harness/agents")

def load_role(name):
    path=ROLES / f"{pathlib.Path(name).name}.md"
    if not path.exists():
        raise ValueError(f"no role named {name}")
    _, header, body=path.read_text().split("---", 2)
    meta=dict(line.split(": ", 1) for line in header.strip().splitlines())
    return meta, body.strip()

def load_roles_prompt():
    roles = [f"- {path.stem}: {load_role(path.stem)[0]['description']}" for path in sorted(ROLES.glob("*.md"))]
    return "Roles for Agent tool:\n" + "\n".join(roles) if roles else None

def ask_model(client, messages, tools=None):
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


def agent_loop(client, messages, lsp_client=None, tools=None):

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

        if not response.tool_calls:
            return response.content

        if response.content:
            print(response.content, file=sys.stderr)


        ctx={"lsp": lsp_client, "client": client, "agent_loop": agent_loop}
        # for tool in response.tool_calls:
        #     result=run_tool(tool.function.name, tool.function.arguments, ctx)
        #     messages.append({
        #         "role": "tool",
        #         "tool_call_id": tool.id,
        #         "content": result
        #     })
        #The old loop did two jobs at once: run a tool, then save its result. Now they're separate: run everything first, then save the results in order.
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

        # we check and compact after execting all current tool calls
        if chat.usage and chat.usage.prompt_tokens > COMPACT_TOKENS:
            compact(client, messages)
    sys.exit(f"Stopped: step limit of {MAX_STEPS} reached")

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

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    p.add_argument("--plan", action="store_true")
    p.add_argument("--verify")
    p.add_argument("--session")
    p.add_argument("--review", action="store_true")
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

    if args.session:
        session=pathlib.Path(".harness/sessions") / f"{pathlib.Path(args.session).name}.json"
        if session.exists():
            messages=json.loads(session.read_text()) + messages

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set. Copy .env.example to .env and add your key.")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    notes=[load_skill_prompt(), load_roles_prompt()]
    for path in (pathlib.Path("AGENTS.md"), MEMORY):
        if path.exists():
            notes.append(f"# {path}\n{path.read_text()}")
    notes = [n for n in notes if n]
    if notes:
        messages.insert(0, {"role": "system", "content": "\n\n".join(notes)})

    lsp_client = LSPClient.from_environment()

    for name, (schema, func) in load_mcp_tools().items():
        TOOLS.append(schema)
        HANDLERS[name] = func

    # result = agent_loop(client, messages, lsp_client=lsp_client)
    # print(result)
    #running agent loop on each plan steps.
    if args.plan:
        steps = make_plan(client, messages)
        if not steps:
            sys.exit("No plan returned")
        for number, step in enumerate(steps, start=1):
            print(f"[step {number}/{len(steps)}] {step}", file=sys.stderr)
            messages.append({"role": "user", "content": f"Step {number} of {len(steps)}: {step}"})
            result = agent_loop(client, messages, lsp_client=lsp_client)

    else:
        result = agent_loop(client, messages, lsp_client=lsp_client)

    if args.review:
        for attempt in range(2):
            verdict = review(client, args.p, result)
            if verdict.strip().startswith("APPROVED"):
                break
            print(f"[review {attempt + 1}] {verdict}", file=sys.stderr)
            messages.append({"role": "user", "content": f"A reviewer found problems:\n{verdict}\n\nFix them, then give the full answer again."})
            result = agent_loop(client, messages, lsp_client=lsp_client)
        else:
            print("[the final answer was not approved by a reviewer]", file=sys.stderr)


    if args.verify:
        for attempt in range(3):
            check = subprocess.run(args.verify, shell=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if check.returncode == 0:
                break
            if attempt == 2:
                sys.exit("Stopped: the check still fails after 3 rounds")
            print(f"[check failed, round {attempt + 1}]", file=sys.stderr)
            messages.append({"role": "user", "content": f"The check `{args.verify}` failed:\n{shorten(check.stdout)}"})
            result = agent_loop(client, messages, lsp_client=lsp_client)
    if args.session:
        session.parent.mkdir(parents=True, exist_ok=True)
        session.write_text(json.dumps([m for m in messages if m["role"] != "system"], indent=2))
    print(result)

if __name__ == "__main__":
    main()
