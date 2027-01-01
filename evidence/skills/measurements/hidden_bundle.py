"""Black-box checks for the three JARVIS tasks. python hidden_bundle.py <task> <repo copy>"""
import json, os, pathlib, subprocess, sys, tempfile
task, repo = sys.argv[1], pathlib.Path(sys.argv[2]).resolve()
sys.path.insert(0, str(repo)); sys.path.insert(0, str(repo / "scripts"))
def failing(root, mods):
    r = subprocess.run([sys.executable, "-m", "unittest", *mods], cwd=root, capture_output=True, text=True, timeout=120)
    assert "\nRan " in r.stderr, "tests did not run"
    return {l for l in r.stderr.splitlines() if l.startswith(("ERROR: ", "FAIL: "))}
def existing(*mods):
    # the exported copy has no .git and no evidence/, so some tests fail untouched: only new failures count
    new = failing(repo, mods) - failing(pathlib.Path(os.environ["BASE"]), mods)
    assert not new, f"new failing tests: {sorted(new)[:3]}"
def call(cwd, name, **args):
    return json.dumps({"type": "assistant", "cwd": str(cwd), "timestamp": "2026-01-01T00:00:00Z",
                       "message": {"content": [{"type": "tool_use", "name": name, "input": args}]}})
if task == "ctx7":
    import route
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        for i, (tool, want) in enumerate((("mcp__Context7__query-docs", True), ("mcp__context7__query-docs", True),
                ("mcp__plugin_Context7_Context7__query-docs", True), ("mcp__Context7__resolve-library-id", False),
                ("mcp__other__query-docs", False))):
            log = t / f"{i}.jsonl"
            log.write_text(call(repo, "Edit", file_path="x") + "\n" + call(repo, tool) + "\n")
            route.remember(f"s{i}", {"required": ["context7"]}, t)
            out = route.gate({"session_id": f"s{i}", "transcript_path": str(log)}, {"context7"}, t)
            assert (not out) == want, f"{tool}: {out}"
    existing("tests.test_route")
elif task == "screen":
    from jarvis import delegate
    def names(text): return [n for n, p in delegate.SENSITIVE if p.search(text)]
    hook = "https://hooks.slack." + "com/services/T0AB12CD/B0EF34GH/abcDEF123ghiJKL456mnoPQR"
    bot = "7123456789:AA" + "Hd-qWeRtYuIoPaSdFgHjKlZxCvBnM12345"
    for bad in (hook, f"post to {hook} now", bot, f"bot{bot}", f"https://api.telegram.org/bot{bot}/sendMessage", f"token is {bot}."):
        assert names(bad), f"not refused: {bad[:30]}"
        assert "access token" in names(bad), f"wrong name for {bad[:30]}: {names(bad)}"
    for good in ("see https://api.slack.com/messaging/webhooks", "the hooks.slack.com/services page", "ratio 12345678:90", "at 10:30:00",
                 "commit 7123456789: fix the parser"):
        assert not names(good), f"refused: {good} {names(good)}"
    existing("tests.test_delegate")
else:
    with tempfile.TemporaryDirectory() as home:
        logs = pathlib.Path(home) / ".claude/projects/p"; logs.mkdir(parents=True)
        def event(day, tool): return json.dumps({**json.loads(call(repo, tool)), "timestamp": day + "T12:00:00Z"})
        (logs / "a.jsonl").write_text("\n".join([event("2026-01-01", "mcp__x__old"), event("2026-01-05", "mcp__x__both"),
                                                 event("2026-01-09", "mcp__x__both")]) + "\n")
        (logs / "b.jsonl").write_text(event("2026-01-02", "mcp__x__old") + "\n")
        def usage(*extra):
            return subprocess.run([sys.executable, "scripts/route.py", "--usage", *extra], cwd=repo, capture_output=True, text=True,
                                  env={**os.environ, "HOME": home}, timeout=60)
        full = json.loads(usage().stdout)
        assert {r["name"] for r in full["seen"]} == {"x__old", "x__both"}
        got = json.loads(usage("--since", "2026-01-05").stdout)
        assert [(r["name"], r["times"], r["logs"], r["last"]) for r in got["seen"]] == [("x__both", 2, 1, "2026-01-09")], got
        assert got["sessions"] in ({"claude-code": 1}, {"claude-code": 2}), got
        for bad in (("--since", "soon"), ("--since",), ("--since", "2026-13-01")):
            r = usage(*bad)
            assert r.returncode != 0 and "Traceback" not in r.stderr, f"{bad}: {r.returncode} {r.stderr[-200:]}"
    existing("tests.test_route")
print("END")
