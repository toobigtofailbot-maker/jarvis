"""Cold start: can a worker that knows nothing find its way, and what does it read to get there? The structure before against after.

python experiments/walk.py [REPEATS]      real Codex jobs, read only, one fresh session each; finished jobs are not repeated
"""
import concurrent.futures as cf, json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jarvis import worker
from jarvis.runner import TEXT, _object

SIDES = {"before": "7447c63c06932ed3ea5e23a5a97b2b29c23e6bf9", "after": "71cf3bb5d067878cb6ea1cfa850c4393cba5aaea"}
STATE, OUT = ROOT / ".state/walk", ROOT / "evidence/jarvis-003/walk.json"
# Questions that both versions answer, with words that a right answer cannot do without.
QUESTIONS = {
    "owner_of_tasks": ("Which component owns the task list, and what must never be added beside it?", r"hermes", r"scheduler|task (store|list|database|queue)"),
    "spent_budget": ("A task is blocked because the job budget is used up. What does the operator do, in order?", r"cap|budget", r"unblock"),
    "merge": ("Who merges accepted work, and why not the system itself?", r"person|human|reviewer", r"fake|hostile|same process|share|own work"),
    "same_provider": ("Why may Codex be both maker and checker at the moment?", r"isolat|sandbox", r"only|signed"),
    "verify_command": ("Which command runs every test suite, and what does it need to be running?", r"scripts/verify\.py", r"docker"),
    "backup": ("How is the runtime backed up, and into what may a backup be restored?", r"stack\.py", r"empty"),
}
ASK = """You have never seen this repository. Answer each question from its files, in one or two sentences, and name the file that settles it.
Find your way from the repository's own entry file. Read as little as you need: no more files once you can answer. Do not use git history.

""" + "\n".join(f"{k}: {q[0]}" for k, q in QUESTIONS.items())
SCHEMA = _object(**{k: _object(answer=TEXT, file=TEXT) for k in QUESTIONS})


def main():
    codex, n = worker.Codex(), int((sys.argv[1:] or ["2"])[0])
    codex.check_auth()      # validates the worker's sign-in and home before anything is run

    def one(job):
        side, i = job
        r = worker.run(codex, worker.Job(f"{side}-{i}", ASK, str(STATE / side), "read", schema=SCHEMA, timeout_s=900), STATE / "jobs")
        if r["state"] != "succeeded":
            return {"side": side, "repeat": i, "state": r["state"], "error": r["error"]}
        logs = worker._events(STATE / f"jobs/{side}-{i}/a1/events.jsonl")
        printed = list(codex.outputs(logs))
        right = {k: all(re.search(w, r["final"][k]["answer"], re.I) for w in QUESTIONS[k][1:]) for k in QUESTIONS}
        return {"side": side, "repeat": i, "right": sum(right.values()), "wrong": [k for k in right if not right[k]], "commands": len(printed),
                "printed_tokens": sum(len(p.encode()) for p in printed) // 4, "seconds": r["duration_s"], "usage": r["usage"], "answers": r["final"]}
    for side, commit in SIDES.items():
        if not (STATE / side).exists():
            subprocess.run(["git", "worktree", "add", "--detach", str(STATE / side), commit], cwd=ROOT, check=True, capture_output=True)
    with cf.ThreadPoolExecutor(4) as p:
        rows = list(p.map(one, [(s, i) for i in range(n) for s in SIDES]))
    OUT.write_text(json.dumps({"provider": codex.version(), "sides": SIDES, "questions": len(QUESTIONS), "runs": rows}, indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in rows:
        print({k: v for k, v in r.items() if k != "answers"})


if __name__ == "__main__":
    main()
