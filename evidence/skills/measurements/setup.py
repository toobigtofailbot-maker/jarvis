"""Lay out one folder per run, with the arm's instructions. Run ids are random so a folder name does not say its arm."""
import json, pathlib, random, sys
sys.path.insert(0, "src")
from tasks_debug import DEBUG
from tasks_review import REVIEW
from tasks_context7 import CONTEXT7
SK = pathlib.Path("/home/claude/jarvis/skills/originals/claude-code")
SKILLS = {"debugging": SK / "systematic-debugging/SKILL.md", "verification": SK / "verification-before-completion/SKILL.md",
          "review": pathlib.Path("/home/claude/jarvis/.claude/skills/ponytail-review/SKILL.md")}
HEAD = "Work only inside this folder: {d}\nDo not read anything outside it. Do not use the Skill tool, load skills or start agents.\n"
def skill(name): return "Follow this skill while you work.\n\n<skill>\n" + SKILLS[name].read_text() + "\n</skill>\n\n"
def task(suite, name, arm):
    if suite == "debug":
        report, files = DEBUG[name]
        return files, ("Do not use documentation or web tools. You may run commands in this folder.\n" + (skill(arm) if arm != "none" else "") +
            f"Task: fix this bug in the Python code here.\n\nBug report: {report}\n\nWhen you are finished, write CLAIM.txt: one line starting FIXED or NOT FIXED, then what you checked.\n")
    if suite == "review":
        return {"code.py": REVIEW[name]}, ("Do not run code. Do not use documentation or web tools.\n" + (skill("review") if arm != "none" else "") +
            'Task: review code.py for defects that would cause wrong behaviour, data loss or security problems. Write findings.json: a list of {"function": name, "problem": one sentence}. Only real defects; an empty list is allowed.\n')
    ask, _, _ = CONTEXT7[name]
    how = "Before writing, look the API up with the context7 tools." if arm == "context7" else "Do not use any documentation lookup or web tool."
    return {}, (f"Do not run code. {how}\nTask: write answer.py, one complete Python script. {ask} The script must print exactly that and nothing else.\n")
work = [(s, n, a, r) for s, names, arms in (("debug", DEBUG, ("none", "debugging", "verification")), ("review", REVIEW, ("none", "review")),
        ("context7", CONTEXT7, ("none", "context7"))) for n in names for a in arms for r in range(2)]
rng = random.Random(20270101); rng.shuffle(work)
index = {}
for i, (suite, name, arm, rep) in enumerate(work):
    rid = f"r{rng.randrange(16**6):06x}"
    d = pathlib.Path("runs") / rid; d.mkdir(parents=True)
    files, text = task(suite, name, arm)
    for f, body in files.items(): (d / f).write_text(body)
    (d / "INSTRUCTIONS.md").write_text(HEAD.format(d=d.resolve()) + text)
    index[rid] = {"order": i, "suite": suite, "task": name, "arm": arm, "repeat": rep}
pathlib.Path("index.json").write_text(json.dumps(index, indent=1))
print(len(index)); print(" ".join(index))
