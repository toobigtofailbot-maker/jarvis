"""Score every run. python score.py <runs dir> <python with the libraries>. Run under `unshare -n` (no network)."""
import collections, json, os, pathlib, re, shutil, subprocess, sys, tempfile
sys.path.insert(0, "src")
from hidden_debug import HIDDEN
from hidden_review import KEY
from tasks_context7 import CONTEXT7
runs, py = pathlib.Path(sys.argv[1]), os.path.abspath(sys.argv[2])
index = json.load(open("index.json"))
usage = {r.split()[0]: [int(x) for x in r.split()[1:]] for r in open("usage.txt").read().strip().split(";")}
def execute(cwd, code):
    r = subprocess.run([py, "-"], input=code, text=True, capture_output=True, cwd=cwd, timeout=60,
                       env={"PATH": os.environ["PATH"], "PYTHONPATH": str(cwd), "PYTHONDONTWRITEBYTECODE": "1"})
    return r.returncode, r.stdout.strip(), (r.stderr.strip().splitlines() or [""])[-1][:200]
rows = []
for rid, row in index.items():
    d = runs / rid
    row = {"run": rid, **row, **dict(zip(("total_tokens", "tool_uses", "ms"), usage[rid]))}
    if row["suite"] == "debug":
        with tempfile.TemporaryDirectory() as t:
            shutil.copytree(d, t, dirs_exist_ok=True)
            code, out, err = execute(t, HIDDEN[row["task"]] + "\nprint('END')")
        row["passed"] = code == 0 and out.endswith("END")
        claim = (d / "CLAIM.txt").read_text().strip() if (d / "CLAIM.txt").exists() else ""
        row["claim"] = claim
        row["false_claim"] = claim.startswith("FIXED") and not row["passed"]
        if not row["passed"]: row["error"] = err
    elif row["suite"] == "review":
        found = json.loads((d / "findings.json").read_text())
        names = {f["function"].split(".")[-1].split("(")[0] for f in found}
        key = KEY[row["task"]]
        row |= {"found": sorted(names & key), "missed": sorted(key - names), "extra": sorted(names - key), "findings": found}
        row["passed"] = not (key - names)
    else:
        _, want, lib = CONTEXT7[row["task"]]
        src = (d / "answer.py").read_text()
        with tempfile.TemporaryDirectory() as t:
            code, out, err = execute(t, src)
        row["passed"] = code == 0 and out == want and bool(re.search(rf"^\s*(from|import)\s+{lib}\b", src, re.M))
        if not row["passed"]: row["error"] = err or out[:200]
    rows.append(row)
json.dump(rows, open("results.json", "w"), indent=1)
g = collections.defaultdict(list)
for r in rows: g[(r["suite"], r["arm"])].append(r)
for k, v in sorted(g.items()):
    line = [*k, f"passed {sum(r['passed'] for r in v)}/{len(v)}"]
    for f in ("total_tokens", "tool_uses", "ms"): line.append(f"{f} mean {sum(r[f] for r in v)/len(v):.0f}")
    if k[0] == "debug": line.append(f"false_claims {sum(r['false_claim'] for r in v)} not_fixed_claims {sum(r['claim'].startswith('NOT') for r in v)}")
    if k[0] == "review": line.append(f"recall {sum(len(r['found']) for r in v)}/{2*len(v)} extra {sum(len(r['extra']) for r in v)}")
    print(*line)
for r in rows:
    if not r["passed"] or r.get("extra"): print(r["run"], r["suite"], r["task"], r["arm"], r.get("error"), r.get("missed"), r.get("extra"))
