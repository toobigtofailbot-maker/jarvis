"""The evidence export: totals that include failures, dependency order, and nothing private."""
import pathlib, sys, unittest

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


class Order(unittest.TestCase):
    def test_a_step_that_ran_before_its_parent_was_accepted_is_reported(self):
        early = {"a": task("a", end=10), "b": task("b", ["a"], start=9)}
        self.assertEqual(evidence.disorder(early), ["b started before a was accepted"])
        early["b"]["runs"][0]["started_at"] = 10
        self.assertEqual(evidence.disorder(early), [])

    def test_a_parent_never_accepted_is_reported(self):
        self.assertTrue(evidence.disorder({"a": task("a", outcome="blocked"), "b": task("b", ["a"], start=99)}))


class Export(unittest.TestCase):
    def test_worker_text_and_local_paths_stay_out(self):
        got = str(evidence.job_row(job("t_1-r1", input_tokens=1)))
        self.assertIn("s-t_1-r1", got)
        self.assertNotIn("private", got)
        self.assertNotIn("someone", got)

    def test_jobs_belong_to_the_exact_task(self):
        self.assertEqual([evidence.owner(j) for j in ("t_ab-r1", "t_ab-plan0", "t_ab-c12p")], ["t_ab"] * 3)


if __name__ == "__main__":
    unittest.main()
