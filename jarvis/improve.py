"""Turns confirmed improvements from memory into work for Hermes, one at a time: python -m jarvis.improve [--run ...]

Checkers leave findings that did not block as unconfirmed `improvement` records. Once an operator, or a checker in another
objective, confirms one, it may become an objective. Nothing is kept here: the event id is the record's id, so Hermes'
own task says whether it was submitted and how it stands. Accepted work still waits on its branch for a reviewer.
"""
import argparse, pathlib, subprocess, sys

from .client import Client, GatewayError

ROOT = pathlib.Path(__file__).resolve().parent.parent
SETTLED = ("done", "archived")
OPENING = "A confirmed improvement to this repository (memory record "


def active(tasks, task):
    for t in tasks:
        body = "" if t["status"] in SETTLED else task(t["id"])["body"] or ""
        if body.startswith(OPENING):
            return body[len(OPENING):].partition(")")[0], t["id"], t["status"]


def submit_next(call):
    """(record id, task id, status) of the improvement now open, or None when there is nothing to do."""
    current = active(call("tasks")["tasks"], lambda tid: call(f"tasks/{tid}"))
    if current:
        return current
    # A task's text reaches workers and perhaps a public commit, so a private record never becomes one.
    rows = [r for r in call("memory")["records"]
            if r["kind"] == "operational" and "improvement" in r["tags"] and (r["status"], r["tier"]) == ("verified", "open")]
    for r in sorted(rows, key=lambda r: r["id"]):
        # Only a reference is stored. The gateway reads the record when it hands the task out, so a deleted one is never repeated.
        got = call("events", {"source": "improve", "event": f"{r['id']}.r{r['revision']}", "payload": {
            "objective": True, "title": f"Improvement from memory record {r['id']}", "body":
            f"{OPENING}{r['id']}) revision {r['revision']}.\n\n"
            "First show the problem with a test that fails now. If it no longer exists, add that test and change nothing else. "
            "Make the smallest change that resolves it, and do not change unrelated behaviour."}})
        status = call(f"tasks/{got['task']}")["status"]
        if status not in SETTLED:
            return got.get("record", r["id"]), got["task"], status
    return None


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--url", default="http://127.0.0.1:8787")
    a.add_argument("--state", type=pathlib.Path, default=ROOT / ".state")
    a.add_argument("--rounds", type=int, default=0, help="also run the runner, for at most this many improvements")
    a, runner = a.parse_known_args()
    call = Client(a.url, (a.state / "tokens/operator-a").read_text(encoding="ascii").strip()).call
    try:
        last = None
        for left in range(a.rounds, -1, -1):
            now = submit_next(call)
            print("nothing confirmed is waiting" if not now else "{}: {} is {}".format(*now), flush=True)
            if not now or not left or now[2] == "blocked" or now[1] == last:      # blocked or unchanged needs a person, not another round
                return
            last = now[1]
            code = subprocess.run([sys.executable, "-m", "jarvis.runner", "--url", a.url, "--state", str(a.state), *runner], cwd=ROOT).returncode
            if code:
                sys.exit(code)
    except GatewayError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
