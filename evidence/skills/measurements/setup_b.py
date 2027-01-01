"""Copies of the repository for the bundle comparison: a plain session against the skills the router picks."""
import json, pathlib, random, shutil, subprocess, io, tarfile
REPO = "/home/claude/jarvis"
TASKS = {
 "ctx7": ("The skill-route stop hook (scripts/route.py) reports context7 as unmet although the session queried it through the claude.ai connector, whose tool is logged as mcp__Context7__query-docs. Fix it.",
          [".claude/skills/objective-delivery", ".claude/skills/ponytail", ".claude/skills/repair-root-cause"], False),
 "screen": ("The data screen in jarvis/delegate.py must also refuse text that holds a Slack incoming-webhook URL or a Telegram bot token, reported under the name 'access token'.",
          [".claude/skills/objective-delivery", ".claude/skills/ponytail"], False),
 "since": ("Add an option --since YYYY-MM-DD to `python scripts/route.py --usage` so that it counts only what happened on or after that day.",
          [".claude/skills/objective-delivery", ".claude/skills/ponytail"], True),
}
work = [(t, a, n) for t in TASKS for a in ("plain", "bundle") for n in range(2)]
rng = random.Random(7); rng.shuffle(work)
blob = subprocess.run(["git", "-C", REPO, "archive", "origin/main"], capture_output=True, check=True).stdout
index = {}
for task, arm, n in work:
    rid = f"b{rng.randrange(16**6):06x}"
    d = pathlib.Path("/tmp/bench/b/runs") / rid; d.mkdir(parents=True)
    tarfile.open(fileobj=io.BytesIO(blob)).extractall(d / "jarvis", filter="data")
    repo = d / "jarvis"
    shutil.rmtree(repo / "evidence")
    text = f"Work only inside this folder: {repo}\nDo not read anything outside it. Do not start agents. Do not commit.\n"
    report, skills, c7 = TASKS[task]
    if arm == "plain":
        for p in (".claude", ".agents", "skills", "AGENTS.md", "CLAUDE.md"):
            x = repo / p
            shutil.rmtree(x) if x.is_dir() else x.unlink()
        text += "Do not use the Skill tool, documentation lookups or web tools.\n"
    else:
        text += "Do not use the Skill tool. First read AGENTS.md, then read and follow each of these files: " + ", ".join(f"{s}/SKILL.md" for s in skills) + ".\n"
        text += "Check library or CLI behaviour you rely on with the context7 tools.\n" if c7 else ""
    (d / "INSTRUCTIONS.md").write_text(text + f"\nTask: {report}\n")
    index[rid] = {"task": task, "arm": arm, "repeat": n}
json.dump(index, open("/tmp/bench/b/index.json", "w"), indent=1)
print(" ".join(index))
