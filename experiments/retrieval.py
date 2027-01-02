"""Does memory find the right record? Public facts from docs/, questions written by a worker that never saw the ranking code.

python experiments/retrieval.py ask       one Codex job writes each set of questions that is missing
python experiments/retrieval.py           scores every method on them; with `embed` it also compares model2vec embeddings, in a container (the
                                         workstation's application control refuses that library, and the gateway runs in a container anyway)
"""
import json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jarvis import memory

SETS = {"dev": 0, "test": 1}      # the ranking was adjusted on `dev`; `test` asks about the other facts and was only used to report
OUT = ROOT / "evidence/jarvis-003"
BASE = "7447c63c06932ed3ea5e23a5a97b2b29c23e6bf9"       # the documents as they were before this work
LIMIT, BUDGET = 10, 1000                                # what a maker's contract allows
ASK = """Below are numbered facts about a software project. For every number in {wanted} write two search requests that this one fact answers:
`question`: what a colleague who does not know the fact would ask, in plain everyday words. Avoid the fact's own distinctive words where a natural synonym exists.
`task`: two or three sentences of a work assignment during which a developer would need this fact, without stating it.
Then write 8 `unrelated` questions about cooking, gardening or travel. Do not read any files.

{facts}"""
EMBED = """import json, sys
from model2vec import StaticModel
m, d = StaticModel.from_pretrained("minishlab/potion-base-8M"), json.load(sys.stdin)
a, b = m.encode(d["facts"]), m.encode(d["queries"])
a /= (a**2).sum(1, keepdims=True)**.5 + 1e-9; b /= (b**2).sum(1, keepdims=True)**.5 + 1e-9
print(json.dumps((b @ a.T).tolist()))"""


def facts():
    """Table rows of four documents, oldest document first: the first cell is the title, the rest the body."""
    out = []
    for name in ("MIRROR", "DECISIONS", "OPERATIONS", "AUTHORIZATION"):
        text = subprocess.run(["git", "show", f"{BASE}:docs/{name}.md"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout
        rows = [[c.strip() for c in x.strip().strip("|").split(" | ")] for x in text.splitlines() if x.startswith("|")]
        out += [{"title": r[0][:200], "body": " ".join(r[1:]), "tags": [], "status": "verified"} for i, r in enumerate(rows)
                if len(r) > 1 and not set("".join(r)) <= set("-| ") and not (i + 1 < len(rows) and set("".join(rows[i + 1])) <= set("-| "))]
    return out


def ask(rows, name):
    from jarvis import worker
    from jarvis.runner import TEXT, _object
    wanted = list(range(SETS[name], len(rows), 2))[:32]
    schema = _object(facts={"type": "array", "items": _object(number={"type": "integer"}, question=TEXT, task=TEXT)}, unrelated={"type": "array", "items": TEXT})
    here = ROOT / ".state/retrieval"
    (here / "empty").mkdir(parents=True, exist_ok=True)
    text = ASK.format(wanted=wanted, facts="\n".join(f"{i}. {r['title']}: {r['body']}" for i, r in enumerate(rows)))
    codex = worker.Codex()
    codex.check_auth()      # validates the worker's sign-in and home before anything is run
    r = worker.run(codex, worker.Job(f"ask-{name}", text, str(here / "empty"), "read", schema=schema, timeout_s=900), here / "jobs")
    assert sorted(f["number"] for f in r["final"]["facts"]) == wanted, r["state"]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"retrieval-questions-{name}.json").write_text(json.dumps({"provider": codex.version(), "usage": r["usage"], **r["final"]}, indent=1) + "\n", encoding="utf-8", newline="\n")


def overlap(rows, query):
    q = memory._stems(query)
    scored = [(len(q & memory._stems(f"{r['title']} {r['body']}")), i) for i, r in enumerate(rows)]
    return [rows[i] for s, i in sorted(scored, key=lambda x: (-x[0], x[1])) if s]


def score(rows, asked, embed=None):
    cases = [(f[k], f["number"], k) for f in asked["facts"] for k in ("question", "task")] + [(q, None, "unrelated") for q in asked["unrelated"]]
    methods = {"newest 10 (before)": lambda i, q: rows[::-1][:10], "word overlap": lambda i, q: memory.fit(overlap(rows, q), LIMIT, BUDGET),
               "memory": lambda i, q: memory.fit(memory.rank(rows, q), LIMIT, BUDGET)}
    if embed:
        r = subprocess.run(["docker", "run", "--rm", "-i", "python:3.14-slim", "sh", "-c", 'pip install -q --root-user-action=ignore model2vec==0.13.0 >&2 && python -c "$0"', EMBED], input=json.dumps({"facts": [f"{r['title']}. {r['body']}" for r in rows], "queries": [c[0] for c in cases]}),
                           capture_output=True, text=True, check=True)
        sims = json.loads(r.stdout)
        methods["embeddings"] = lambda i, q: memory.fit([rows[j] for j in sorted(range(len(rows)), key=lambda j: -sims[i][j])], LIMIT, BUDGET)
    out = {}
    for name, find in methods.items():
        got = [(find(i, q), n, kind) for i, (q, n, kind) in enumerate(cases)]
        row = {}
        for kind in ("question", "task"):
            places = [next((p for p, r in enumerate(found, 1) if r is rows[n]), 0) for found, n, k in got if k == kind]
            row[kind] = {"found": round(sum(map(bool, places)) / len(places), 3), "first": round(places.count(1) / len(places), 3),
                         "mean_reciprocal_rank": round(sum(1 / p for p in places if p) / len(places), 3)}
        row["tokens_loaded"] = round(sum(memory.tokens(f"{r['title']} {r['body']}") for found, _, _ in got for r in found) / len(got))
        row["unrelated_left_empty"] = round(sum(not found for found, _, k in got if k == "unrelated") / len(asked["unrelated"]), 3)
        out[name] = row
    return out


def main():
    rows = facts()
    if sys.argv[1:] == ["ask"]:
        return [ask(rows, n) for n in SETS if not (OUT / f"retrieval-questions-{n}.json").exists()]
    result = {"records": len(rows), "tokens_if_all_loaded": sum(memory.tokens(f"{r['title']} {r['body']}") for r in rows)}
    for n in SETS:
        asked = json.loads((OUT / f"retrieval-questions-{n}.json").read_text(encoding="utf-8"))
        result[n] = {"questions": 2 * len(asked["facts"]), "methods": score(rows, asked, *sys.argv[1:])}
        for name, m in result[n]["methods"].items():
            print(f"{n:5}{name:20}", *(f"{k}: found {m[k]['found']:.0%} first {m[k]['first']:.0%}" for k in ("question", "task")),
                  f"tokens {m['tokens_loaded']}", f"empty when unrelated {m['unrelated_left_empty']:.0%}", sep=" | ")
    (OUT / "retrieval.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
