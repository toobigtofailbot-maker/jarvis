"""Scripted Codex-protocol worker for the end-to-end test. No model involved."""
import json, pathlib, sys, time

marks, args = pathlib.Path(sys.argv[1]), sys.argv[2:]
if args == ["--version"]:
    print("scripted 1")
elif args[:2] == ["login", "status"]:
    print("Logged in using ChatGPT")
else:
    prompt, here = sys.stdin.read(), pathlib.Path(".")

    def out(o):
        print(json.dumps(o), flush=True)

    def once(name):
        try:
            (marks / name).touch(exist_ok=False)
            return True
        except FileExistsError:
            return False
    out({"type": "thread.started", "thread_id": "0000aaaa-1111-2222-3333-444455556666"})
    if "quota" in prompt and once("limited"):
        out({"type": "turn.failed", "error": {"message": "You've hit your usage limit."}})
        sys.exit(1)
    task = prompt.rsplit("TASK: ", 1)[-1]
    if prompt.startswith("ROLE: planner"):
        step = {"acceptance": ["tests pass"], "body": "scripted"}
        final = {"children": [{**step, "title": "add double", "parents": []}, {**step, "title": "add triple", "parents": [0]}]}
    elif prompt.startswith("ROLE: maker"):
        final = "done"
        if "slow" in task and once("slow"):
            time.sleep(60)
        if "meddle" in task:
            (here / "config").mkdir(exist_ok=True)
            (here / "config/x.json").write_text("{}")
        for name, n in (("double", 2), ("triple", 3)):
            if name in task:
                wrong = name == "double" and "FEEDBACK" not in prompt
                (here / f"{name}.py").write_text(f"def {name}(x):\n    return x * {9 if wrong else n}\n")
                (here / f"tests/test_{name}.py").write_text(
                    f"import unittest\nfrom {name} import {name}\n\n\nclass T(unittest.TestCase):\n"
                    f"    def test_it(self):\n        self.assertEqual({name}(2), {2 * n})\n")
        if "slow" in task:
            (here / "slow.txt").write_text("x\n")
    else:
        final = {"verdict": "accept", "summary": "reviewed", "lesson": "tests live in tests/", "findings": []}
    out({"type": "item.completed", "item": {"type": "agent_message", "text": final if isinstance(final, str) else json.dumps(final)}})
    out({"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}})
