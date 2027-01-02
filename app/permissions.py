import fnmatch
import json
import os
import sys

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
