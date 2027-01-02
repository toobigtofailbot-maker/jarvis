"""Gives each step of the pipeline its context: the contract of its folder and the few memory records it allows.

Contracts are `context/<project>/<stage>/CONTEXT.md` in the trusted checkout (layer 2 of ICM). The line that starts
with "- Memory" is the whole permission: shelves, number of records and tokens. What is not named there is not loaded.
"""
import json, pathlib, re

from .capability import tree_digest
from .memory import brief, tokens

ROOT = pathlib.Path(__file__).resolve().parent.parent
STAGES = {"planner": "01_plan", "maker": "02_make", "checker": "03_check"}
SHELVES = ("project", "operational", "learning", "shared")      # personal memory is never for a worker
MEMORY = re.compile(r"^- Memory \(by relevance\): (?P<kinds>`\w+`(?:, `\w+`)*); at most (?P<limit>\d+) records, (?P<budget>\d+) tokens$", re.M)


class NoContract(RuntimeError):
    """Without a contract nobody has decided what this step may load, so it does not run."""


def contract(project, role, root=ROOT):
    folder = pathlib.Path(root) / "context" / project / STAGES[role]
    try:
        text = (folder / "CONTEXT.md").read_text(encoding="utf-8")
    except OSError:
        raise NoContract(f"project {project} has no contract for {STAGES[role]}; copy context/_templates/project") from None
    found = MEMORY.findall(text)
    if len(found) != 1:
        raise NoContract(f"{folder / 'CONTEXT.md'} needs exactly one memory line")
    kinds, limit, budget = re.findall(r"`(\w+)`", found[0][0]), int(found[0][1]), int(found[0][2])
    if not set(kinds) <= set(SHELVES) or not 1 <= limit <= 20 or not 1 <= budget <= 8000:
        raise NoContract(f"{folder / 'CONTEXT.md'} asks for more memory than a step may have")
    return {"text": text, "digest": tree_digest(folder), "kinds": kinds, "limit": limit, "budget": budget}


def load(client, project, role, query, root=ROOT):
    """The prompt section for one job, and a receipt of exactly what went in."""
    c = contract(project, role, root)
    rows = client.call("memory/search", {"query": query[:20000], "kinds": c["kinds"], "limit": c["limit"], "budget": c["budget"]})["records"]
    text = f"CONTRACT of this step:\n{c['text']}\n{brief(rows)}"
    return text, {"role": role, "contract": c["digest"], "records": [{k: r[k] for k in ("id", "revision", "status")} for r in rows],
                  "tokens": tokens(text)}


def main():
    """Check every contract: python -m jarvis.context"""
    for project in json.loads((ROOT / "config/projects.json").read_text(encoding="utf-8")):
        for role in STAGES:
            c = contract(project, role)
            print(f"{project} {STAGES[role]}: {tokens(c['text'])} tokens, {', '.join(c['kinds'])}, {c['limit']} records, {c['budget']} tokens")


if __name__ == "__main__":
    main()
