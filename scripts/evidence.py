"""Export one objective's record: python scripts/evidence.py <task id> <output folder> [--state DIR] [--url URL]

Writes objective.json (native tasks, runs, verdicts, order, usage) and skill-receipts.json. Prompts, worker
prose, transcripts, credentials and local paths are left out.
"""
import argparse, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from jarvis.client import Client
from usage import summarise


def owner(job_id):
    return job_id.rsplit("-", 1)[0]


def job_row(r):
    return {**{k: r[k] for k in ("job_id", "attempt", "provider", "version", "state", "duration_s", "session_id", "usage")},
            "effort": r["request"]["effort"], "model": r["request"]["model"]}


def accepted_at(t):
    return next((r["ended_at"] for r in reversed(t["runs"]) if r["outcome"] == "completed"), None)


def disorder(tasks):
    """Every step that began before a step it depends on was accepted."""
    out = []
    for t in tasks.values():
        for p in t["parents"]:
            done = accepted_at(tasks[p])
            if t["runs"] and (done is None or t["runs"][0]["started_at"] < done):
                out.append(f"{t['id']} started before {p} was accepted")
    return out


def collect(api, state, root):
    tasks, todo = {}, [root]
    while todo:
        tid = todo.pop()
        if tid not in tasks:
            tasks[tid] = api.call(f"tasks/{tid}")
            todo += tasks[tid]["parents"]
    results = [r for f in sorted((state / "jobs").glob("*/a*/result.json"))
               if owner((r := json.loads(f.read_text(encoding="utf-8")))["job_id"]) in tasks]
    receipts = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((state / "jobs").glob("*/skills.json")) if owner(f.parent.name) in tasks]
    rows = []
    for t in tasks.values():
        rec = api.call(f"tasks/{t['id']}/records")
        for v in rec["verdicts"]:
            v["receipt"] = {k: x for k, x in v["receipt"].items() if k not in ("test_log", "skills")}
        for h in rec["handoffs"]:
            h["evidence"].pop("skills", None)
        rows.append({**{k: t[k] for k in ("id", "title", "body", "status", "objective", "parents", "children", "accepted_head", "runs")}, **rec})
    return {"objective": root, "tasks": rows, "order_violations": disorder(tasks), "jobs": [job_row(r) for r in results],
            "usage": summarise(results), "usage_total": summarise(results, by_role=False)}, receipts


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("task")
    a.add_argument("out", type=pathlib.Path)
    a.add_argument("--state", type=pathlib.Path, default=ROOT / ".state")
    a.add_argument("--url", default="http://127.0.0.1:8787")
    a = a.parse_args()
    api = Client(a.url, (a.state / "tokens/operator-a").read_text(encoding="ascii").strip())
    record, receipts = collect(api, a.state, a.task)
    a.out.mkdir(parents=True, exist_ok=True)
    for name, data in (("objective.json", record), ("skill-receipts.json", receipts)):
        (a.out / name).write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(record['tasks'])} tasks, {len(record['jobs'])} jobs, {len(receipts)} receipts, order violations: {record['order_violations']}")


if __name__ == "__main__":
    main()
