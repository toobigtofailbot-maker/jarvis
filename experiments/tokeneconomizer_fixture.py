"""Synthetic worker turns with a known answer, judged by TokenEconomizer's model-free rules."""
import json, tempfile

from tokeneconomizer.loopguard import SpiralState, is_stuck
from tokeneconomizer.toolprune.codex import CANDIDATE_CAPABILITIES, CodexUntoolProfile, inspect_usage

FAIL = "FAIL: test_{0}\nAssertionError: {1} != {2}\nFAILED (failures=1)"


WORDS = "parse empty stale order merge utc quota retry limit token clock state".split()


def steps(kind, n=36):
    """(tool, args, output, failed) for one turn."""
    for i in range(n):
        if i % 3 == 0:
            yield "bash", {"command": "sed -n 1,80p jarvis/health.py"}, "def f(): ...", False
        elif i % 3 == 1:
            yield "edit", {"path": f"jarvis/{'health' if kind != 'wide' else 'm' + str(i)}.py"}, "ok", False
        else:
            stuck, word = kind in ("same-failure", "wide"), WORDS[i // 3]
            done = kind == "steady" or kind == "slow-progress" and i > 24
            out = FAIL.format("x", 1, 2) if stuck else FAIL.format("x", i, i * 7) if kind == "changing-numbers" else FAIL.format(word, repr(word), "'ok'")
            yield "bash", {"command": "python -m unittest"}, "OK" if done else out, not done


def flagged(kind):
    s = SpiralState()
    for i, (tool, args, out, failed) in enumerate(steps(kind), 1):
        s.update(tool, args, out, failed=failed)
        if is_stuck(s):
            return i
    return None


def prune(uses_skills, sessions=10):
    """Which packages it would switch off after sessions shaped like ours."""
    with tempfile.TemporaryDirectory() as tmp:
        p, first = CodexUntoolProfile("jarvis", tmp, fresh=True), {}
        for n in range(sessions):
            mask = p.begin_task(f"t{n}", problem_statement="Add a pure health evaluator and tests")
            for c in mask["logical_capabilities"]:
                first.setdefault(c, n)
            with tempfile.NamedTemporaryFile("w", suffix=".jsonl", dir=tmp) as f:
                cmds = ["python -m unittest"] + ["cat .agents/skills/ponytail/SKILL.md"] * uses_skills
                for i, c in enumerate(cmds):
                    f.write(json.dumps({"type": "item.completed", "item": {"id": f"i{i}", "type": "command_execution", "command": c,
                                                                           "status": "completed", "exit_code": 0}}) + "\n")
                f.flush()
                p.observe(inspect_usage(f.name), resolved=True)
        return {"ever_masked_from_session": first, "protected": p.state["ever_completed"]}


cases = {k: flagged(k) for k in ("same-failure", "wide", "changing-numbers", "changing-failures", "slow-progress", "steady")}
print(json.dumps({
    "loop_guard": {"note": "'changing-numbers' fails with new numbers each time (5 != 7, then 3 != 9); the tool drops digits before comparing",
                   "flagged_at_step_of_36": cases, "expected_stuck": ["same-failure", "wide"],
                   "correct": all((cases[k] is not None) == (k in ("same-failure", "wide")) for k in cases),
                   "incumbent": "JARVIS has a time limit and a three-review limit; neither looks inside a turn"},
    "pruning": {"candidates": sorted(CANDIDATE_CAPABILITIES), "sessions_reading_skills": prune(True), "sessions_not_reading_skills": prune(False)}}))
