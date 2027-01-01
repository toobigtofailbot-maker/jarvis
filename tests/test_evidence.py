"""The evidence export: totals that include failures, dependency order, and nothing private."""
import json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import evidence, usage


def job(job_id, state="succeeded", **use):
    return {"job_id": job_id, "attempt": 1, "provider": "codex", "version": "v", "state": state, "duration_s": 2.4, "session_id": "s-" + job_id,
            "usage": use or None, "final": "private", "artifacts": "C:/Users/someone/x", "request": {"prompt": "private", "effort": "medium", "model": None}}


def task(tid, parents=(), start=0, end=10, outcome="completed", **k):
    return {"id": tid, "title": tid, "status": "done", "parents": list(parents), "children": [], "accepted_head": "a" * 40,
            "runs": [{"id": 1, "outcome": outcome, "summary": "ok", "started_at": start, "ended_at": end}], **k}


class Usage(unittest.TestCase):
    def test_cached_and_uncached_input_are_separate_and_failures_count(self):
        got = usage.summarise([job("t_1-r1", input_tokens=100, cached_input_tokens=90, output_tokens=5),
                               job("t_1-r2", "failed", input_tokens=10, cached_input_tokens=0, output_tokens=1), job("t_1-c3", "timed_out")])
        self.assertEqual({k: got["maker"][k] for k in ("attempts", "failed", "input_tokens", "cached_input_tokens", "uncached_input_tokens")},
                         {"attempts": 2, "failed": 1, "input_tokens": 110, "cached_input_tokens": 90, "uncached_input_tokens": 20})
        self.assertEqual(got["checker"]["usage_unknown"], 1)

    def test_a_probe_follow_up_counts_as_checking(self):
        self.assertEqual(list(usage.summarise([job("t_1-c3p", input_tokens=1)])), ["checker"])


    def test_a_resumed_codex_session_reports_running_totals(self):
        first, second = job("t_1-c3", input_tokens=200, cached_input_tokens=50), job("t_1-c3p", input_tokens=300, cached_input_tokens=140)
        first["session_id"] = second["session_id"] = "same"
        got = usage.summarise([first, second])["checker"]
        self.assertEqual((got["input_tokens"], got["cached_input_tokens"], got["uncached_input_tokens"]), (300, 140, 160))

    def test_an_interrupted_attempt_is_counted_as_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp) / "jobs/t_1-r1/a1"
            d.mkdir(parents=True)
            (d / "job.json").write_text(json.dumps({"job_id": "t_1-r1", "attempt": 1, "provider": "codex", "version": "v", "effort": "low", "model": None}))
            got = usage.summarise(usage.load(pathlib.Path(tmp)))["maker"]
            self.assertEqual((got["attempts"], got["unknown"], got["usage_unknown"]), (1, 1, 1))


class Order(unittest.TestCase):
    def test_a_step_that_ran_before_its_parent_was_accepted_is_reported(self):
        early = {"a": task("a", end=10), "b": task("b", ["a"], start=9)}
        self.assertEqual(evidence.disorder(early), ["b started before a was accepted"])
        early["b"]["runs"][0]["started_at"] = 10
        self.assertEqual(evidence.disorder(early), [])

    def test_a_parent_never_accepted_is_reported(self):
        self.assertTrue(evidence.disorder({"a": task("a", outcome="blocked"), "b": task("b", ["a"], start=99)}))


class Api:
    """A gateway whose every free text is hostile."""
    def call(self, path):
        bad = "Tests fail: C:\\Users\\owner\\.state token LEAK"
        if path.endswith("records"):
            return {"handoffs": [{"run": 1, "head": "b" * 40, "maker": "maker-a", "at": 1, "evidence": {"base": "c" * 40, "changed": ["x.py"], "changed_count": 1,
                                  "job": "t_1-r1", "usage": None, "note": bad}}],
                    "verdicts": [{"run": 2, "head": "b" * 40, "verdict": "changes", "checker": "checker-a", "at": 2, "receipt": {
                        "tests_passed": True, "test_log": bad, "findings": [{"path": bad, "problem": bad, "severity": bad, "line": 1}],
                        "probes": [{"name": bad, "exit_code": 1, "output": bad}], "surprise": bad}}]}
        return {**task("t_1"), "objective": True, "body": bad, "result": bad, "runs": [{"id": 1, "outcome": "blocked", "summary": bad, "started_at": 1, "ended_at": 2}]}


class Export(unittest.TestCase):
    def test_no_free_text_reaches_the_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            record, receipts = evidence.collect(Api(), pathlib.Path(tmp), "t_1")
        got = json.dumps([record, receipts])
        self.assertNotIn("LEAK", got)
        self.assertNotIn("owner", got)
        v = record["tasks"][0]["verdicts"][0]
        self.assertEqual((v["findings"], v["probe_exit_codes"], v["tests_passed"]), (1, [1], True))

    def test_worker_text_and_local_paths_stay_out(self):
        got = str(evidence.job_row(job("t_1-r1", input_tokens=1)))
        self.assertIn("s-t_1-r1", got)
        self.assertNotIn("private", got)
        self.assertNotIn("someone", got)

    def test_jobs_belong_to_the_exact_task(self):
        self.assertEqual([evidence.owner(j) for j in ("t_ab-r1", "t_ab-plan0", "t_ab-c12p")], ["t_ab"] * 3)


if __name__ == "__main__":
    unittest.main()
