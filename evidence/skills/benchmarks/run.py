"""Matched comparison: the same model answers each task with and without one skill; the answer is run offline.

python run.py context7|ponytail <out.json> [repeats]
Needs the CODEX variable (a codex executable), the signed-in home for workers (jarvis/worker.py; no personal settings or
instructions are loaded) and the image skill-bench:local (Dockerfile beside this file). Generated code runs only in that image with no network.
"""
import collections, concurrent.futures as cf, json, os, pathlib, re, subprocess, sys, tempfile, time

from tasks import CONTEXT7, IMPORTS, PONYTAIL

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from jarvis.worker import Codex
LOOKUPS = ("resolve-library-id", "query-docs")
# The account's apps (GitHub among them) and plugins arrive even with --ignore-user-config; no arm may have them.
OFF = ("apps", "plugins", "remote_plugin", "computer_use", "browser_use", "browser_use_external", "browser_use_full_cdp_access",
       "in_app_browser", "image_generation", "multi_agent", "shell_tool")
SKILL = HERE.parents[2] / ".agents/skills/ponytail/SKILL.md"
ASK = "Write one complete Python {what}. Reply with only the code, in one ```python block. Do not run commands.\n\n"


def prompt(suite, task, arm):
    if suite == "context7":
        text = ASK.format(what="script") + CONTEXT7[task][0] + " The script must print exactly that and nothing else."
        if arm == "with":
            text += " Before writing, look the API up with the context7 tools."
    else:
        text = ASK.format(what="module (definitions only, no demo)") + PONYTAIL[task][0]
        if arm == "with":
            text = "Follow this skill while you write.\n\n" + SKILL.read_text(encoding="utf-8") + "\n\n" + text
    return text


def offline(code):
    r = subprocess.run(["docker", "run", "--rm", "-i", "--network", "none", "--cap-drop", "ALL", "--security-opt",
                        "no-new-privileges", "--memory", "1g", "--pids-limit", "200", "--entrypoint", "/venv/bin/python",
                        "skill-bench:local", "-"], input=code.encode(), capture_output=True, timeout=120)
    return r.returncode, r.stdout.decode(errors="replace").strip(), r.stderr.decode(errors="replace").strip()


def score(suite, task, code):
    """(passed, why not). A hidden test must reach its last line, so an early exit is no pass."""
    if suite == "context7":
        exit_code, out, err = offline(code)
        used = re.search(rf"^\s*(from|import)\s+{IMPORTS[task]}\b", code, re.M)
        passed = exit_code == 0 and out == CONTEXT7[task][1] and bool(used)
    else:
        exit_code, out, err = offline(code + "\n\n" + PONYTAIL[task][1] + "\nprint('REACHED THE END')\n")
        passed = exit_code == 0 and out.endswith("REACHED THE END")
    return passed, "" if passed else (err.splitlines() or [f"printed {out[:120]!r}"])[-1][:200]


def one(suite, task, arm, n, logs, env):
    cmd = [os.environ["CODEX"], "exec", "--json", "--ignore-user-config", "--ignore-rules", "--sandbox", "read-only",
           "--skip-git-repo-check", "-c", 'approval_policy="never"', "-c", 'windows.sandbox="elevated"',
           "-c", 'web_search="disabled"', "-c", 'model_reasoning_effort="medium"']
    # As the worker does: nothing about this computer or its user goes with the prompt.
    cmd += [x for c in ("include_environment_context=false", "include_permissions_instructions=false",
                        "include_apps_instructions=false", "skills.include_instructions=false", "allow_login_shell=false")
            for x in ("-c", c)]
    cmd += [x for name in OFF for x in ("--disable", name)]
    if suite == "context7" and arm == "with":
        cmd += ["-c", 'mcp_servers.context7.url="https://mcp.context7.com/mcp"',
                "-c", 'mcp_servers.context7.default_tools_approval_mode="approve"']
    row = {"suite": suite, "task": task, "arm": arm, "repeat": n}
    with tempfile.TemporaryDirectory() as empty:
        start = time.time()
        r = subprocess.run([*cmd, "-"], input=prompt(suite, task, arm).encode(), capture_output=True, cwd=empty, env=env, timeout=600)
        row["seconds"] = round(time.time() - start, 1)
    (logs / f"{suite}-{task}-{arm}-{n}.jsonl").write_bytes(r.stdout)
    events = [json.loads(x) for x in r.stdout.decode(errors="replace").splitlines() if x.startswith("{")]
    items = [e["item"] for e in events if e.get("type") == "item.completed"]
    usage = [e["usage"] for e in events if e.get("type") == "turn.completed"]
    said = [i["text"] for i in items if i["type"] == "agent_message"]
    row |= {"usage": usage[-1] if usage else None,
            "context7_calls": sum(i.get("server") == "context7" and i.get("tool") in LOOKUPS and i.get("status") == "completed"
                                  for i in items),
            # every tool call that is not a Context7 lookup, by name
            "other_tool_calls": collections.Counter(
                f"{i.get('server') or i['type']}.{i.get('tool') or ''}" for i in items
                if i["type"] in ("mcp_tool_call", "command_execution", "web_search")
                and not (i.get("server") == "context7" and i.get("tool") in LOOKUPS))}
    block = re.search(r"```(?:python)?\n(.*?)```", said[-1] if said else "", re.S)
    if not block:
        return row | {"passed": None, "error": "no answer"}       # the run failed, not the code
    code = block[1]
    (logs / f"{suite}-{task}-{arm}-{n}.py").write_text(code, encoding="utf-8")
    passed, why = score(suite, task, code)
    row |= {"passed": passed, "code_lines": sum(bool(x.strip()) and not x.strip().startswith("#") for x in code.splitlines())}
    return row | ({"error": why} if why else {})


def main():
    suite, out, repeats = sys.argv[1], pathlib.Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 1
    logs = pathlib.Path(tempfile.gettempdir()) / f"skill-bench-{suite}"     # transcripts stay outside the repository
    logs.mkdir(exist_ok=True)
    codex = Codex([os.environ["CODEX"]])
    codex.check_auth()              # refuses a home that is missing, unsigned or holds anything personal
    env = codex.env()
    names = CONTEXT7 if suite == "context7" else PONYTAIL
    work = [(suite, t, a, n) for n in range(repeats) for t in names for a in ("without", "with")]
    with cf.ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(lambda w: one(*w, logs, env), work))
    out.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8", newline="\n")
    for arm in ("without", "with"):
        got = [r for r in rows if r["arm"] == arm]      # a run with no answer counts as not passed, cost and all
        tok = [r["usage"] for r in got if r["usage"]]
        print(arm, f"passed {sum(bool(r['passed']) for r in got)}/{len(got)}",
              {k: sum(u.get(k, 0) for u in tok) for k in ("input_tokens", "cached_input_tokens", "output_tokens")},
              "seconds", round(sum(r["seconds"] for r in got)), "lines", sum(r.get("code_lines", 0) for r in got))


if __name__ == "__main__":
    main()
