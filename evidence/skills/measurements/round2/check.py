"""Hidden acceptance for the objective 'admit post-patch-validation into the runtime registry'. check.py <repo copy>"""
import json, pathlib, subprocess, sys, tempfile
repo = pathlib.Path(sys.argv[1]).resolve(); sys.path.insert(0, str(repo))
from jarvis import skills
from jarvis.capability import tree_digest
out = {}
def check(name, fn):
    try: out[name] = bool(fn())
    except Exception as e: out[name] = f"{type(e).__name__}: {e}"[:160]
folder = repo / skills.FOLDER / "post-patch-validation"
def row(): return next(r for r in skills.load(repo / "config/skills.json") if r["id"] == "post-patch-validation")
def chosen(role, feedback):
    return [r["id"] for r in skills.select(skills.load(repo / "config/skills.json"), "jarvis", role, "fix it", feedback, repo)[0]]
check("registry loads with the row", lambda: row()["status"] == "active")
check("digest matches the files a worker opens", lambda: row()["digest"] == tree_digest(folder))
check("maker with feedback gets it", lambda: "post-patch-validation" in chosen("maker", "rejected: x"))
check("maker without feedback does not", lambda: "post-patch-validation" not in chosen("maker", ""))
check("checker does not", lambda: "post-patch-validation" not in chosen("checker", "rejected: x"))
check("licence is recorded truthfully", lambda: "CC BY-SA" in row()["license"].replace("CC-BY-SA", "CC BY-SA"))
check("third-party notice names the new copy", lambda: any("post-patch-validation" in l and (".agents/skills" in l or "runtime" in l.lower())
      for l in (repo / "THIRD_PARTY_NOTICES.md").read_text().splitlines()))
def suite():
    r = subprocess.run([sys.executable, "-m", "unittest", "tests.test_skills"], cwd=repo, capture_output=True, text=True, timeout=120)
    return sorted(l for l in r.stderr.splitlines() if l.startswith(("ERROR: ", "FAIL: ")))
check("no new failing skill test", lambda: not set(suite()) - set(json.loads(pathlib.Path(__file__).with_name("baseline.json").read_text())))
print(json.dumps(out))
