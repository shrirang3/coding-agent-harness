import argparse
import json
import os
import pathlib
import subprocess
import sys

from openai import OpenAI

from app.agent import agent_loop, make_plan, review, Stopped
from app.lsp_client import LSPClient
from app.mcp_client import load_mcp_tools
from app.schemas import TOOLS
from app.skills import load_roles_prompt, load_skill_prompt, skill_body
from app.tools import HANDLERS, MEMORY, shorten

# Configuration comes from the environment.
API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

def close_open_calls(messages):
    answered = {m["tool_call_id"] for m in messages if m["role"] == "tool"}
    fixed =[]
    for m in messages:
        fixed.append(m)
        for call in m.get("tool_calls") or []:
            if call["id"] not in answered:
                fixed.append({"role": "tool", "tool_call_id": call["id"],
                              "content": "Interrupted: the program stopped here. This may or may not have happened. Check before trying again."})
    return fixed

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

    # if args.session:
    #     session=pathlib.Path(".harness/sessions") / f"{pathlib.Path(args.session).name}.json"
    #     if session.exists():
    #         messages=json.loads(session.read_text()) + messages

    save = None
    if args.session:
        session=pathlib.Path(".harness/sessions") / f"{pathlib.Path(args.session).name}.json"
        if session.exists():
            messages=close_open_calls(json.loads(session.read_text())) + messages

        def save():
            session.parent.mkdir(parents=True, exist_ok=True)
            temp = session.with_suffix(".tmp")
            temp.write_text(json.dumps([m for m in messages if m["role"] != "system"], indent=2))
            os.replace(temp, session)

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

    # With --plan, run the agent loop once for each step.
    if args.plan:
        steps = make_plan(client, messages)
        if not steps:
            sys.exit("No plan returned")
        for number, step in enumerate(steps, start=1):
            print(f"[step {number}/{len(steps)}] {step}", file=sys.stderr)
            messages.append({"role": "user", "content": f"Step {number} of {len(steps)}: {step}"})
            result = agent_loop(client, messages, lsp_client=lsp_client, save=save)

    else:
        result = agent_loop(client, messages, lsp_client=lsp_client, save=save)

    if args.review:
        for attempt in range(2):
            verdict = review(client, args.p, result)
            if verdict.strip().startswith("APPROVED"):
                break
            print(f"[review {attempt + 1}] {verdict}", file=sys.stderr)
            messages.append({"role": "user", "content": f"A reviewer found problems:\n{verdict}\n\nFix them, then give the full answer again."})
            result = agent_loop(client, messages, lsp_client=lsp_client, save=save)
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
            result = agent_loop(client, messages, lsp_client=lsp_client, save=save)
    if args.session:
        session.parent.mkdir(parents=True, exist_ok=True)
        session.write_text(json.dumps([m for m in messages if m["role"] != "system"], indent=2))
    print(result)

def cli():
    try:
        main()
    except Stopped as e:
        sys.exit(f"Stopped: {e}")

if __name__ == "__main__":
    cli()
