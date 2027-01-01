"""python score_b.py <runs dir>. Run under `unshare -n`."""
import collections, json, pathlib, shutil, subprocess, sys, tempfile
runs = pathlib.Path(sys.argv[1])
index = json.load(open("index.json"))
usage = {r.split()[0]: [int(x) for x in r.split()[1:]] for r in open("usage.txt").read().strip().split(";")}
rows = []
for rid, row in index.items():
    with tempfile.TemporaryDirectory() as t:
        shutil.copytree(runs / rid / "jarvis", t, dirs_exist_ok=True)
        r = subprocess.run([sys.executable, "hidden_bundle.py", row["task"], t], capture_output=True, text=True, timeout=300)
    ok = r.returncode == 0 and r.stdout.strip().endswith("END")
    rows.append({"run": rid, **row, **dict(zip(("total_tokens", "tool_uses", "ms"), usage[rid])), "passed": ok,
                 **({} if ok else {"error": (r.stderr.strip().splitlines() or ["?"])[-1][:200]})})
json.dump(rows, open("results.json", "w"), indent=1)
for task in (None, "ctx7", "screen", "since"):
    for arm in ("plain", "bundle"):
        v = [r for r in rows if r["arm"] == arm and task in (None, r["task"])]
        print(task or "ALL", arm, f"passed {sum(r['passed'] for r in v)}/{len(v)}",
              *(f"{f} {sum(r[f] for r in v) / len(v):.0f}" for f in ("total_tokens", "tool_uses", "ms")))
for r in rows:
    if not r["passed"]: print(r["run"], r["task"], r["arm"], r["error"])
