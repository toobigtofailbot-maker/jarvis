from copy import deepcopy
import unittest

from jarvis.diagnostics import diagnose


def task(id, **fields):
    return {"id": id, "title": id, "status": "ready", "objective": True,
            "parents": [], "runs": [], **fields}


def run(summary):
    return {"outcome": None, "summary": summary}


class Diagnostics(unittest.TestCase):
    def test_selection_order_and_read_only(self):
        snapshot = {
            "tasks": [task("z"), task("ordinary", objective=False),
                      task("b", objective=False), task("a")],
            "rejected_plans": {"b": ["first", "last"], "ordinary": []},
        }
        original = deepcopy(snapshot)
        waiting = {"cause": "waiting", "detail": "", "steps": {"done": 0, "total": 0},
                   "attempts": 0}
        self.assertEqual(diagnose(snapshot), {
            "schema": 1, "unreadable": 0, "objectives": [
                dict(waiting, id="a", title="a"),
                dict(waiting, id="b", title="b", cause="plan-rejected", detail="last", attempts=2),
                dict(waiting, id="z", title="z"),
            ],
        })
        self.assertEqual(snapshot, original)
        del snapshot["rejected_plans"]
        self.assertEqual([entry["id"] for entry in diagnose(snapshot)["objectives"]], ["a", "z"])

    def test_priority_and_last_summary(self):
        steps = [
            task("z", objective=False, status="blocked", runs=[run("old"), run("latest")]),
            task("a", objective=False, status="blocked", runs=[run("second")]),
            task("empty", objective=False, status="blocked"),
            task("null", objective=False, status="blocked", runs=[run("old"), run(None)]),
        ]
        cases = [
            (task("o", status="done", parents=["z"]), "accepted", ""),
            (task("o", status="done"), "accepted", ""),
            (task("o", status="blocked"), "plan-rejected", "reason"),
            (task("o", status="blocked", parents=["absent", "z", "a"]), "step-blocked", "latest"),
            (task("o", status="blocked", parents=["absent"], runs=[run("old"), run("new")]),
             "blocked", "new"),
            (task("o", parents=["missing", "absent"]), "missing-step", "missing"),
            (task("o", parents=["empty", "a"]), "step-blocked", ""),
            (task("o", parents=["null", "a"]), "step-blocked", ""),
            (task("o", parents=["o"]), "waiting", ""),
        ]
        for objective, cause, detail in cases:
            with self.subTest(objective=objective):
                snapshot = {"tasks": [objective, *steps], "rejected_plans": {"o": ["reason"]}}
                entry, = diagnose(snapshot)["objectives"]
                self.assertEqual((entry["cause"], entry["detail"]), (cause, detail))

    def test_direct_steps_and_attempts(self):
        snapshot = {
            "tasks": [
                task("o", parents=["done", "blocked", "missing"], runs=[run("own")]),
                task("done", objective=False, status="done", runs=[run(None)] * 2),
                task("blocked", objective=False, status="blocked", runs=[run("stop")] * 3),
            ],
            "rejected_plans": {"o": ["one", "two"]},
        }
        self.assertEqual(diagnose(snapshot)["objectives"], [{
            "id": "o", "title": "o", "cause": "step-blocked", "detail": "stop",
            "steps": {"done": 1, "total": 3}, "attempts": 8,
        }])

    def test_triage_is_not_waiting(self):
        snapshot = {"tasks": [task("a", status="triage"), task("b", status="triage", runs=[run("no budget")])]}
        self.assertEqual([(e["cause"], e["detail"]) for e in diagnose(snapshot)["objectives"]], [("unplanned", ""), ("parked", "no budget")])

    def test_invalid_snapshot(self):
        for snapshot in (None, [], "tasks", {}, {"tasks": None}, {"tasks": {}}, {"tasks": ()}):
            with self.subTest(snapshot=snapshot), self.assertRaises(ValueError):
                diagnose(snapshot)

    def test_invalid_rejected_plans(self):
        for rejected in (None, [], {1: []}, {"o": "retry"}, {"unused": [None, "retry"]}):
            with self.subTest(rejected=rejected), self.assertRaises(ValueError):
                diagnose({"tasks": [], "rejected_plans": rejected})

    def test_unreadable_tasks(self):
        base = task("bad")
        bad = [None, [], "bad"]
        bad.extend({key: value for key, value in base.items() if key != missing} for missing in base)
        bad.extend({**base, key: None} for key in base)
        bad.extend([task("bad", objective=1), task("bad", parents=["ok", 1]),
                    task("bad", parents="ok"), task("bad", runs={})])
        for malformed in (None, [], {}, {"outcome": None}, {"summary": None},
                          {"outcome": 0, "summary": ""}, {"outcome": "", "summary": False}):
            bad.append(task("bad", runs=[run("ok"), malformed]))
        result = diagnose({"tasks": [*bad, task("o", parents=["bad"])]})
        self.assertEqual(result["unreadable"], len(bad))
        entry, = result["objectives"]
        self.assertEqual((entry["cause"], entry["detail"]), ("missing-step", "bad"))

    def test_hostile_strings_and_original_ids(self):
        raw = " \x1b[31mA\x1b[0m\x00\x7f\r\n  fake\t\x1b]0;hidden\x07" + "x" * 32
        clean = "A fake [redacted]"
        snapshot = {
            "tasks": [
                task("z", parents=[raw]),
                task(raw, title=raw, status="blocked", runs=[run(raw)]),
                task("b", parents=[clean]),
                task("c", status="blocked", runs=[run(raw)]),
            ],
            "rejected_plans": {raw: [raw]},
        }
        rejected, missing, blocked, step = diagnose(snapshot)["objectives"]
        self.assertEqual((rejected["id"], rejected["title"], rejected["detail"]), (clean,) * 3)
        self.assertEqual((missing["cause"], missing["detail"]), ("missing-step", clean))
        self.assertEqual((blocked["cause"], blocked["detail"]), ("blocked", clean))
        self.assertEqual((step["cause"], step["detail"]), ("step-blocked", clean))
        self.assertEqual(step["attempts"], 1)

    def test_private_use_title_and_summary(self):
        snapshot = {"tasks": [
            task("o", title="\ue000", status="blocked", runs=[run("Retry \U000f0000")])
        ]}
        entry, = diagnose(snapshot)["objectives"]
        self.assertEqual((entry["title"], entry["detail"]), ("\ue000", "Retry \U000f0000"))

    def test_controls_inside_terminal_sequences(self):
        for title in ("A\x1bPqhidden\x07private\x1b\\B", "A\x1b[3\x001mB",
                      "A\x1b\x07[31mB", "A\x1b[31\x07mB", "A\x9b3\x1c1mB",
                      "A\x1b\x09]0;hidden\x07B", "A\x1b\x07Pqhidden\x1b\\B",
                      "A\x9dhidden\x9cB", "A\x1b[3\x851mB"):
            with self.subTest(title=title):
                snapshot = {"tasks": [task("o", title=title, status="blocked", runs=[run(title)])]}
                entry, = diagnose(snapshot)["objectives"]
                self.assertEqual((entry["title"], entry["detail"]), ("AB", "AB"))

    def test_redaction_and_length_boundaries(self):
        token = "aB0_" * 7 + "xy-"
        commit = "0123456789abcdef" * 2 + "01234567"
        prefix = "!" * 190
        cases = [
            (token, token),
            ("A\x85B", "A B"),
            (token + "-", "[redacted]"),
            (commit, commit),
            (commit.upper(), "[redacted]"),
            ("hash " + commit, "hash [redacted]"),
            (prefix + commit, prefix + "[redacted]"),
            (prefix + commit + "!", prefix + "[redacted…"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                entry, = diagnose({"tasks": [task(raw)]})["objectives"]
                self.assertEqual(entry["id"], expected)

    def test_redact_summaries_that_only_match_commit_after_cleaning(self):
        commit = "0123456789abcdef" * 2 + "01234567"
        for summary in (" " + commit, "\n" + commit, commit[:32] + "\x00" + commit[32:]):
            with self.subTest(summary=summary):
                snapshot = {"tasks": [task("o", status="blocked", runs=[run(summary)])]}
                entry, = diagnose(snapshot)["objectives"]
                self.assertEqual(entry["detail"], "[redacted]")

    def test_redaction_across_escapes_with_controls(self):
        for escape in ("\x1b(\x07B", "\x1b[3\x80;1m", "\x9b3\x80;1m"):
            with self.subTest(escape=escape):
                raw = "x" * 16 + escape + "x" * 16
                snapshot = {"tasks": [task("o", title=raw, status="blocked", runs=[run(raw)])]}
                entry, = diagnose(snapshot)["objectives"]
                self.assertEqual((entry["title"], entry["detail"]), ("[redacted]", "[redacted]"))
