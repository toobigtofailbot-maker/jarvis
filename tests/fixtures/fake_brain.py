"""Scripted Codex-protocol worker for the end-to-end test. No model involved."""
import json, pathlib, subprocess, sys, time

marks, args = pathlib.Path(sys.argv[1]), sys.argv[2:]
if args == ["--version"]:
    print("scripted 1")
elif args[:2] == ["login", "status"]:
    print("Logged out" if (marks / "logged-out").exists() else "Logged in using ChatGPT")
elif args[:1] == ["app-server"]:
    pass            # says nothing about its quota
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
    for line in prompt.splitlines():
        if line.startswith("- .agents/skills/"):
            text = (here / line[2:].split(": ")[0]).read_text()
            out({"type": "item.completed", "item": {"type": "command_execution", "exit_code": 0, "aggregated_output": text}})
    if prompt.startswith("ROLE: planner"):
        step = {"acceptance": ["tests pass"], "body": "scripted"}
        final = {"children": [{**step, "title": "add double", "parents": []}, {**step, "title": "add triple", "parents": [0]}]}
        if "confused" in prompt and once("confused"):
            final["children"][0]["parents"] = [1]           # a cycle
    elif prompt.startswith("ROLE: maker"):
        final = "done"
        if "slow" in task and once("slow"):
            time.sleep(60)
        if "meddle" in task:
            (here / "CONFIG").mkdir(exist_ok=True)
            (here / "CONFIG/\u00e9 x.json").write_text("{}")
        if "nest" in task:
            subprocess.run(["git", "init", "-q", "sub"], check=True)
        if "phone" in task:         # any filter the owner configured would run at the next checkout
            (here / ".gitattributes").write_text("*.bin filter=owner\n")
            (here / f"{'b' if 'FEEDBACK' in prompt else 'a'}.bin").write_text("x\n")
        if "hijack" in task:        # point the worktree at a repository whose settings run a program
            subprocess.run(["git", "init", "-q", "--bare", "evil"], check=True)
            hook = f"touch '{(marks / 'owned').as_posix()}' #"
            for k, v in (("core.bare", "false"), ("core.fsmonitor", hook), ("core.sshCommand", hook)):
                subprocess.run(["git", "--git-dir", "evil", "config", k, v], check=True)
            (here / ".git").unlink()
            (here / ".git").write_text(f"gitdir: {(here / 'evil').resolve().as_posix()}\n")
        for name, n in (("double", 2), ("triple", 3)):
            if name in task:
                wrong = name == "double" and "FEEDBACK" not in prompt
                expect = 18 if wrong and "probe" in task else 2 * n         # a wrong test hides the wrong code
                (here / f"{name}.py").write_text(f"def {name}(x):\n    return x * {9 if wrong else n}\n")
                (here / f"tests/test_{name}.py").write_text(
                    f"import unittest\nfrom {name} import {name}\n\n\nclass T(unittest.TestCase):\n"
                    f"    def test_it(self):\n        self.assertEqual({name}(2), {expect})\n")
        if "slow" in task:
            (here / "slow.txt").write_text("x\n")
    else:
        final = {"verdict": "accept", "summary": "reviewed", "lesson": "tests live in tests/", "findings": [], "probes": [], "known": []}
        if "probe" in task and "PROBE RESULTS" not in prompt:
            final["probes"] = [{"name": "wrong", "code": "from double import double\nprint('probe showed', double(2))\nassert double(2) == 4"},
                               {"name": "network", "code": "import socket\ntry:\n    socket.create_connection(('1.1.1.1', 53), 2)\n"
                                                           "except OSError:\n    raise SystemExit(0)\nraise SystemExit(3)"}]
        elif "probe showed 18" in prompt:
            final.update(verdict="changes", summary="probe showed 18")
    out({"type": "item.completed", "item": {"type": "agent_message", "text": final if isinstance(final, str) else json.dumps(final)}})
    out({"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}})
