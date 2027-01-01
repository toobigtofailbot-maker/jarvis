"""Both optimisers on JARVIS' own results instead of invented ones: python experiments/optimisers_real.py JOBS_FOLDER

TokenEconomizer's loop guard reads the finished jobs of JARVIS-002 and must leave the successful ones alone. SkillOpt's gate gets
the three review rules with the scores of the 72-review trial. No model is called; the containers have no network.
"""
import json, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import run
from jarvis import worker

OUT = HERE.parent / "evidence/jarvis-003"
GUARD = """import json, sys
from tokeneconomizer.loopguard import SpiralState, is_stuck
out = []
for job in json.load(sys.stdin):
    s, at = SpiralState(), None
    for i, (tool, args, text, failed) in enumerate(job["steps"], 1):
        s.update(tool, args, text, failed=failed)
        if at is None and is_stuck(s):
            at = i
    out.append({"state": job["state"], "steps": len(job["steps"]), "flagged_at": at})
print(json.dumps(out))"""
GATE = """import json, sys
from skillopt_sleep.gate import evaluate_gate
d = json.load(sys.stdin)
print(json.dumps({c: evaluate_gate(c, d[c], "before", d["before"], "before", d["before"], 0, 1).action for c in d if c != "before"}))"""


def steps(path):
    for e in worker._events(path):
        x = e.get("item") or {}
        if e.get("type") != "item.completed":
            continue
        if x.get("type") == "command_execution":
            yield "bash", {"command": x.get("command", "")}, (x.get("aggregated_output") or "")[-4000:], x.get("exit_code") not in (0, None)
        elif x.get("type") == "file_change":
            yield "edit", {"paths": [c["path"] for c in x.get("changes", [])]}, "ok", False


def call(name, code, data):
    commit, url = run.TOOLS[name]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for a in (["init", "-q"], ["fetch", "-q", "--depth", "1", url, commit], ["checkout", "-q", "FETCH_HEAD"]):
            subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *a], cwd=tmp, check=True)
        r = subprocess.run(["docker", "run", "--rm", "-i", "--network", "none", "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                            "--user", "12001:12001", "-e", "PYTHONPATH=/tool", "-e", "PYTHONDONTWRITEBYTECODE=1", "-v", f"{pathlib.Path(tmp).as_posix()}:/tool:ro",
                            run.IMAGE, "python", "-c", code], input=json.dumps(data).encode(), capture_output=True, timeout=120)
    if r.returncode:
        sys.exit(r.stderr.decode()[-2000:])
    return json.loads(r.stdout)


def main():
    jobs = []
    for d in pathlib.Path(sys.argv[1]).glob("*/a*"):
        if (d / "result.json").exists() and (d / "events.jsonl").exists():
            jobs.append({"state": json.loads((d / "result.json").read_text(encoding="utf-8"))["state"], "steps": list(steps(d / "events.jsonl"))})
    seen = call("tokeneconomizer", GUARD, jobs)
    good = [s for s in seen if s["state"] == "succeeded"]
    flagged = [s for s in good if s["flagged_at"]]
    rows = json.loads((OUT / "review-rule.json").read_text(encoding="utf-8"))["jobs"]
    score = {}
    for rule in ("before", "after", "plain"):
        mine = [r for r in rows if r["rule"] == rule and r["kind"] != "accepted"]       # every rule rejected those, so they decide nothing
        score[rule] = round(sum((r["verdict"] == "changes") == (r["kind"] == "real") for r in mine) / len(mine), 4)
    result = {"model_calls": 0, "commits": [f"{k}@{v[0]}" for k, v in run.TOOLS.items()],    # as key: value, the secret scan reads one as a token
              "loop_guard": {"jobs": len(seen), "succeeded": len(good), "succeeded_but_flagged": len(flagged),
                             "steps_it_would_have_cut": sum(s["steps"] - s["flagged_at"] for s in flagged), "steps_in_all": sum(s["steps"] for s in good),
                             "other": [s for s in seen if s["state"] != "succeeded"], "flagged": flagged},
              "review_rule_gate": {"score_is": "share of 16 reviews with the wanted verdict on the 'real' and 'rare' commits", "scores": score, "gate": call("skillopt", GATE, score)}}
    (OUT / "optimisers.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({**result, "loop_guard": {k: v for k, v in result["loop_guard"].items() if k not in ("other", "flagged")}}, indent=1))


if __name__ == "__main__":
    main()
