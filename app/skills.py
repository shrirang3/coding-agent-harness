import glob
import os
import pathlib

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
