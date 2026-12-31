"""Summarise worker effort from durable job results: python scripts/usage.py [state-dir]"""
import collections, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
KINDS = {"p": "planner", "r": "maker", "c": "checker"}      # -plan0, -r5, -c6


def load(state):
    """Every attempt, also the ones that a crash left without a result."""
    for d in sorted((state / "jobs").glob("*/a*")):
        if (d / "result.json").exists():
            yield json.loads((d / "result.json").read_text(encoding="utf-8"))
        elif (d / "job.json").exists():
            r = json.loads((d / "job.json").read_text(encoding="utf-8"))
            yield {**{k: r[k] for k in ("job_id", "attempt", "provider", "version")}, "state": "unknown", "duration_s": None,
                   "session_id": None, "usage": None, "request": r}


def spent(results):
    """Each attempt with its own usage. Codex reports a running total per session, so a resumed one repeats the earlier part."""
    totals = {}
    for r in results:
        use = r["usage"] or {}
        if r["provider"] == "codex" and use:
            before = totals.get(r["session_id"], {})
            totals[r["session_id"]] = use
            use = {k: v - before.get(k, 0) for k, v in use.items() if isinstance(v, int)}
        yield {**r, "usage": use}


def summarise(results, by_role=True):
    """Subscription usage in tokens. No money: metered billing is refused by the adapter."""
    rows = collections.defaultdict(collections.Counter)
    for r in spent(results):
        tail = r["job_id"].rsplit("-", 1)[-1]
        row = rows[KINDS.get(tail[0], "other") if by_role else "all"]
        row["attempts"] += 1
        row[r["state"]] += 1
        row["seconds"] += round(r["duration_s"] or 0)
        use = r["usage"]
        row["usage_unknown"] += not use
        for k, v in use.items():
            if isinstance(v, int):
                row[k] += v
        # Cached input is cheaper, not free, and how it counts against a subscription is not published to us.
        row["uncached_input_tokens"] += use.get("input_tokens", 0) - use.get("cached_input_tokens", 0)
    return {k: dict(v) for k, v in sorted(rows.items())}


if __name__ == "__main__":
    state = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / ".state"
    print(json.dumps(summarise(load(state)), indent=1))
