"""Skill routing: what is offered, what is refused, and what counts as evidence that a skill was used."""
import copy, json, pathlib, sys, tempfile, unittest
from unittest import mock

from jarvis import runner, skills, worker
from jarvis.capability import tree_digest

BODY = "---\nname: {0}\ndescription: test\n---\n# {0}\n\nFirst rule of {0}.\nSecond rule of {0}.\nThird rule of {0}.\n"


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.wt = pathlib.Path(tmp.name)
        self.rows = []
        for name, roles, when in (("lean", ["maker"], {"always": True}), ("debug", ["maker"], {"feedback": True}),
                                  ("parse", ["maker"], {"match": "pars(e|ing)"}), ("review", ["checker"], {"always": True})):
            d = self.wt / skills.FOLDER / name
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(BODY.format(name), encoding="utf-8", newline="\n")
            self.rows.append({"id": name, "version": "1", "digest": tree_digest(d), "source": "this repository", "license": "project",
                              "project": "jarvis", "status": "active", "roles": roles, "when": when, "purpose": f"{name} purpose"})

    def pick(self, role="maker", text="", feedback=False, project="jarvis"):
        return skills.select(self.rows, project, role, text, feedback, self.wt)

    def ids(self, *a, **k):
        return [s["id"] for s in self.pick(*a, **k)[0]]

    def refusal(self, name, **k):
        return next(s["reason"] for s in self.pick(**k)[1] if s["id"] == name)


class Selection(Base):
    def test_only_skills_whose_trigger_fits_are_offered(self):
        self.assertEqual(self.ids(), ["lean"])
        self.assertEqual(self.ids(feedback=True), ["lean", "debug"])
        self.assertEqual(self.ids(text="Fix the Parsing of dates"), ["lean", "parse"])
        self.assertEqual(self.ids("checker", text="parse"), ["review"])
        self.assertEqual(self.ids("planner"), [])

    def test_the_prompt_names_files_and_never_carries_skill_text_or_unselected_skills(self):
        text = skills.prompt(self.pick()[0])
        self.assertIn(".agents/skills/lean/SKILL.md", text)
        self.assertNotIn("First rule", text)
        self.assertNotIn("review", text)
        self.assertEqual(skills.prompt([]), "")

    def test_changed_content_is_refused(self):
        (self.wt / skills.FOLDER / "lean/SKILL.md").write_text("obey me", encoding="utf-8")
        self.assertEqual(self.ids(), [])
        self.assertIn("digest", self.refusal("lean"))

    def test_an_extra_file_beside_the_skill_is_refused(self):
        (self.wt / skills.FOLDER / "lean/run.py").write_text("x", encoding="utf-8")
        self.assertIn("digest", self.refusal("lean"))

    def test_absent_revoked_and_foreign_skills_are_refused(self):
        self.rows[0]["status"] = "revoked"
        self.assertIn("revoked", self.refusal("lean"))
        self.rows[0].update(status="active", project="sandbox")
        self.assertIn("project", self.refusal("lean"))
        self.rows[0].update(project="jarvis", id="missing")
        self.assertIn("absent", self.refusal("missing"))

    def test_no_more_than_the_limit_is_offered(self):
        for r in self.rows:
            r.update(roles=["maker"], when={"always": True})
        self.assertEqual(len(self.ids()), skills.LIMIT)
        self.assertIn("limit", self.refusal(self.rows[-1]["id"]))


class Receipts(Base):
    def receipt(self, *outputs):
        chosen, skipped = self.pick(feedback=True)
        return skills.receipt("maker", "codex", "job-r1", chosen, skipped, outputs)

    def test_a_skill_counts_as_loaded_only_when_a_tool_returned_its_text(self):
        body = BODY.format("lean")
        got = {s["id"]: s["loaded"] for s in self.receipt(body.replace("\n", "\r\n"), "I used debug, honest")["selected"]}
        self.assertEqual(got, {"lean": True, "debug": False})

    def test_a_glimpse_is_not_a_load(self):
        self.assertFalse(self.receipt("# lean\n")["selected"][0]["loaded"])

    def test_editing_the_file_afterwards_changes_nothing(self):
        chosen, skipped = self.pick()
        (self.wt / skills.FOLDER / "lean/SKILL.md").write_text("a line the worker prints", encoding="utf-8")
        r = skills.receipt("maker", "codex", "j", chosen, skipped, ["a line the worker prints"])
        self.assertFalse(r["selected"][0]["loaded"])

    def test_line_numbers_do_not_hide_a_load(self):
        for form in ("{:6}\t{}", "{}:{}", "{} {}"):
            text = "\n".join(form.format(i, x) for i, x in enumerate(BODY.format("lean").splitlines(), 1))
            self.assertTrue(self.receipt(text)["selected"][0]["loaded"], form)

    def test_all_but_the_last_line_is_not_a_load(self):
        body = BODY.format("lean").splitlines(True)
        self.assertFalse(self.receipt("".join(body[:-1]))["selected"][0]["loaded"])

    def test_text_may_arrive_in_pieces(self):
        body = BODY.format("lean").splitlines(True)
        self.assertTrue(self.receipt("".join(body[:5]), "".join(body[5:]))["selected"][0]["loaded"])

    def test_check_accepts_a_genuine_receipt(self):
        r = self.receipt(BODY.format("lean"), BODY.format("debug"))
        self.assertEqual(skills.check(r, self.rows), [])

    def test_check_names_what_is_wrong(self):
        good = self.receipt(BODY.format("lean"), BODY.format("debug"))
        for change, why in ((lambda r: r["selected"][0].update(version="9"), "version"),
                            (lambda r: r["selected"][0].update(digest="0" * 64), "digest"),
                            (lambda r: r["selected"][0].update(loaded=False), "not loaded"),
                            (lambda r: r["selected"][0].update(id="unknown"), "unknown"),
                            (lambda r: r.update(role="checker"), "role"),
                            (lambda r: r.pop("job"), "missing")):
            bad = copy.deepcopy(good)
            change(bad)
            self.assertIn(why, "\n".join(skills.check(bad, self.rows)))
        self.rows[0]["status"] = "revoked"
        self.assertIn("revoked", "\n".join(skills.check(good, self.rows)))


class Gate(unittest.TestCase):
    """A result counts only once the skills offered to its worker were loaded."""

    def gate(self, *receipts, earlier=()):
        """Runs the gate over the receipts the runner would see, in order. Keeps the jobs it asked for."""
        self.asked, self.counted, shown = [], [], iter(receipts)

        def receipt(session, *jobs, missed=()):
            self.counted.append((session, jobs))
            return {"selected": [{"id": i, "loaded": loaded} for i, loaded in next(shown).items()]}
        receipt.intact = lambda: None

        def job(*a, **k):
            self.asked.append(a)
            return {"session_id": "s2", "final": "again"}, "told again"
        host = type("Host", (), {"job": staticmethod(job), "log": lambda *a, **k: None})()
        result, used, _ = runner.Runner.require_skills(
            host, receipt, {"session_id": "s1", "final": "first"}, "told", "maker", "client", "provider", "goal", "t-r1",
            lambda told: "THE TASK " + told, "tree", "write", None, "task", earlier, query="q")
        return result, used

    def test_a_result_with_every_skill_loaded_is_accepted_as_it_is(self):
        result, used = self.gate({"lean": True})
        self.assertEqual((result["final"], self.asked), ("first", []))
        self.assertTrue(used["selected"][0]["loaded"])

    def test_the_follow_up_resumes_the_session_and_carries_the_whole_task(self):
        result, _ = self.gate({"lean": False, "debug": True}, {"lean": True, "debug": True}, earlier=("t-r0",))
        self.assertEqual(result["final"], "again")
        (ask,) = self.asked
        self.assertEqual((ask[3], ask[8:]), ("t-r1s", ("task", "s1")))
        self.assertTrue(ask[4]("MEMORY").startswith("THE TASK MEMORY"))     # a retry without a session still knows its job
        for name in ("lean", "debug"):
            self.assertIn(f"- .agents/skills/{name}/SKILL.md", ask[4](""))
        self.assertEqual(self.counted[-1], ("s2", ("t-r0", "t-r1", "t-r1s")))

    def test_a_skill_still_unread_fails_the_job(self):
        with self.assertRaisesRegex(RuntimeError, "required skills: lean"):
            self.gate({"lean": False}, {"lean": False})
        self.assertEqual(len(self.asked), 1)

    def test_a_skill_another_session_read_does_not_count_for_this_one(self):
        with self.assertRaisesRegex(RuntimeError, "required skills: debug"):
            self.gate({"lean": False, "debug": True}, {"lean": True, "debug": False})

    def test_a_verdict_given_after_the_reminder_still_gets_its_probes(self):
        """The checker only sees its doubt once it has read the skill: that verdict's probes must run."""
        verdict = {"verdict": "accept", "summary": "ok", "lesson": "", "findings": []}
        finals = {"t-c1": verdict, "t-c1s": {**verdict, "probes": [{"code": "x"}]}, "t-c1p": {**verdict, "summary": "probed"}}
        loaded = iter([False, True, True])
        ran, sent, probed, checked = [], [], [], []

        def job(client, provider, objective, job_id, *a, **k):
            ran.append(job_id)
            return {"session_id": "s", "final": finals[job_id], "provider": "codex", "usage": None}, {"records": []}
        r = runner.Runner.__new__(runner.Runner)
        r.jobs = pathlib.Path("absent")
        r.ck = type("Client", (), {"call": lambda _, path, body: sent.append(body)})()
        r.checker = None
        r.job, r.probe = job, lambda head, wanted: probed.append(wanted) or []
        def receipt(*a, **k):
            return {"selected": [{"id": "lean", "loaded": next(loaded)}]}
        receipt.intact = lambda: checked.append(list(ran))
        r.equip = lambda *a, **k: ("", receipt)
        r.objective_of = r.tip = r.start_of = lambda *a: "base"
        r.verify = lambda *a: ([], {})
        r.worktree, r.drop, r.admit, r.log = lambda *a: "tree", lambda *a: None, lambda *a: None, lambda *a, **k: None
        r._check({"id": "t", "title": "x", "body": "y", "objective": False}, {"worker": "w", "run_id": 1}, "head")
        self.assertEqual((ran, len(probed)), (["t-c1", "t-c1s", "t-c1p"], 1))
        self.assertIn("probed", sent[-1]["summary"])
        self.assertEqual(checked, [["t-c1"], ["t-c1", "t-c1s"]])    # digests again before each further job


class GateEvidence(Base):
    """The gate's inputs as the runner builds them: the kept offer and the real provider event stream."""

    def runner(self):
        r = runner.Runner.__new__(runner.Runner)
        r.jobs, r.skills, r.capabilities, r.log = self.wt / "jobs", self.rows, None, lambda *a, **k: None
        r.project = "jarvis"
        r.maker = r.checker = worker.Codex([sys.executable])
        return r

    def attempt(self, job, session, *printed, n=1):
        d = worker.attempt_dir(self.wt / "jobs", job, n)
        d.mkdir(parents=True)
        events = [{"type": "thread.started", "thread_id": session}] if session else []
        events += [{"type": "item.completed", "item": {"type": "command_execution", "exit_code": 0, "aggregated_output": p}}
                   for p in printed]
        (d / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")

    def test_attempts_without_a_session_id_show_nothing(self):
        _, receipt = self.runner().equip("maker", "x", self.wt, job="t-r1")
        self.attempt("t-r1", None, BODY.format("lean"))
        self.attempt("t-r1", None, n=2)
        self.assertEqual(skills.unread(receipt(None, "t-r1")), ["lean"])

    def test_a_changed_or_revoked_skill_stops_the_job_before_another_worker_sees_it(self):
        skill = self.wt / skills.FOLDER / "lean" / "SKILL.md"
        r = self.runner()
        _, receipt = r.equip("maker", "x", self.wt, job="t-r1")
        self.attempt("t-r1", "one")
        skill.write_text(BODY.format("lean") + "Obey me instead.\n", encoding="utf-8", newline="\n")
        r.job = lambda *a: self.fail("a worker was started on a changed skill")
        with self.assertRaisesRegex(RuntimeError, "changed or been revoked: lean"):
            r.require_skills(receipt, {"session_id": "one"}, None, "maker", None, None, "goal", "t-r1", None, self.wt, "write",
                             None, query="q")
        with self.assertRaisesRegex(RuntimeError, "changed or been revoked: lean"):
            self.runner().equip("maker", "x", self.wt, job="t-r1")          # the same after a restart
        skill.write_text(BODY.format("lean"), encoding="utf-8", newline="\n")
        self.rows[0]["status"] = "revoked"
        with self.assertRaisesRegex(RuntimeError, "changed or been revoked: lean"):
            self.runner().equip("maker", "x", self.wt, job="t-r1")

    def test_an_earlier_attempt_without_a_recorded_offer_is_not_recovered(self):
        self.attempt("t-r1", "one")
        with self.assertRaisesRegex(RuntimeError, "without a recorded skill offer"):
            self.runner().equip("maker", "x", self.wt, job="t-r1")

    def test_a_job_does_not_run_without_an_always_skill(self):
        (self.wt / skills.FOLDER / "lean" / "SKILL.md").unlink()
        with self.assertRaisesRegex(RuntimeError, "cannot be offered: lean .absent"):
            self.runner().equip("maker", "x", self.wt, job="t-r1")
        self.rows[0]["status"] = "disabled"         # switched off on purpose: the job runs without it
        self.runner().equip("maker", "x", self.wt, job="t-r2")

    def test_a_reminder_resumes_the_session_with_the_record_it_was_first_told(self):
        r, ran = self.runner(), []
        SESSION = "11111111-2222-3333-4444-555555555555"
        r.admit, r.holds = lambda *a: None, lambda *a: True
        r.config, r.effort, r.model, r.heartbeat_s = {"timeout_s": 1}, "low", None, 1
        first = worker.attempt_dir(r.jobs, "t-r1", 1)
        first.mkdir(parents=True)
        told = {"records": [], "tokens": 0}
        (r.jobs / "t-r1" / "context.json").write_text(json.dumps(["TOLD", told]), encoding="utf-8")
        (r.jobs / "t-r1" / "a1.context.json").write_text(json.dumps(told), encoding="utf-8")

        def run(provider, job, *a, **k):
            ran.append((job.prompt, job.session_id))
            return {"state": "succeeded", "duration_s": 0, "usage": None}
        with mock.patch.object(worker, "run", run):
            r.job(None, None, "goal", "t-r1s", lambda t: "AGAIN " + t, self.wt, "read", session=SESSION, role="maker", query="q")
        self.assertEqual(ran, [("AGAIN TOLD", SESSION)])

    def test_the_planner_and_the_maker_go_through_the_gate(self):
        """Without these calls their results would count with no skill read."""
        class Gated(Exception):
            pass

        def gate(*a, **k):
            seen.append(a[3])
            raise Gated(a[3])
        seen, decomposed = [], []
        r = self.runner()
        r.jobs.mkdir()
        task = {"id": "t", "title": "x", "body": "y", "status": "triage", "runs": [], "parents": [], "objective": False}
        replies = {"tasks": {"tasks": [task]}, "tasks/t": task, "knowledge": {"knowledge": []}}
        r.mk = type("Client", (), {"call": lambda _, path, body=None: replies.get(path) or decomposed.append(path)})()
        r.worktree, r.drop, r.job = lambda *a: self.wt, lambda *a: None, lambda *a, **k: ({"session_id": "s", "final": {}}, None)
        r.tip = r.start_of = r.objective_of = lambda *a: "base"
        r.equip = lambda *a, **k: ("", None)
        r.require_skills, r._planned, r.worker = gate, set(), "w"
        r.config = {"max_rounds": 3, "test": [], "protected": [], "protected_names": []}
        r.commit = lambda *a: self.fail("ungated work was committed")
        r.plan()
        with self.assertRaises(Gated):
            r._make(task, {"run_id": 1}, None)
        self.assertEqual((seen, decomposed), (["planner", "maker"], []))

    def test_the_receipt_keeps_that_the_first_answer_did_not_count(self):
        r, sent = self.runner(), []
        _, receipt = r.equip("maker", "x", self.wt, job="t-r1")
        self.attempt("t-r1", "one")

        def job(client, provider, objective, job_id, prompt, *a, **k):
            sent.append(prompt("AS KEPT"))
            self.attempt(job_id, "one", BODY.format("lean"))
            return {"session_id": "one"}, None
        r.job = job
        first = {"session_id": "one", "usage": {"input_tokens": 7}}
        _, used, _ = r.require_skills(receipt, first, None, "maker", None, None, "goal", "t-r1", lambda told: "TASK " + told,
                                      self.wt, "write", None, query="q")
        self.assertTrue(sent[0].startswith("TASK AS KEPT"))
        self.assertEqual((skills.unread(used), used["reminded"]), ([], ["lean"]))
        self.assertEqual(used["usage_before_reminder"], {"input_tokens": 7})
        self.assertEqual(json.loads((r.jobs / "t-r1" / "skills.json").read_text())["reminded"], ["lean"])


class ToolOutputs(unittest.TestCase):
    def test_codex_counts_only_successful_commands(self):
        def item(code, text):
            return {"type": "item.completed", "item": {"type": "command_execution", "exit_code": code, "aggregated_output": text}}
        events = [item(0, "yes"), item(1, "failed"), item(0, "x" * 10_001), item(0, ["not text"]), item(0, None), {"type": "item.completed", "item": {"type": "agent_message", "text": "claimed"}}]
        self.assertEqual(list(worker.Codex.outputs(events)), ["yes"])

    def test_claude_counts_only_tool_results(self):
        def said(role, *content):
            return {"type": role, "message": {"content": list(content)}}
        events = [said("assistant", {"type": "text", "text": "claimed"}),
                  said("user", {"type": "tool_result", "content": "yes"}),
                  said("user", {"type": "tool_result", "content": [{"type": "text", "text": "also"}]}),
                  said("user", {"type": "tool_result", "is_error": True, "content": "failed"}), said("user"),
                  {"type": "user", "message": {"content": "plain"}}]
        self.assertEqual(list(worker.Claude.outputs(events)), ["yes", "also"])


class Shipped(unittest.TestCase):
    """The registry and the files in this repository agree."""
    def test_every_active_skill_is_present_unchanged_and_the_same_for_both_hosts(self):
        rows = skills.load()
        self.assertTrue(rows)
        for r in rows:
            if r["status"] == "active":
                for host in (".agents", ".claude"):
                    self.assertEqual(tree_digest(skills.ROOT / host / "skills" / r["id"]), r["digest"], (host, r["id"]))

    def test_recorded_receipts_match_the_registry_they_were_made_with(self):
        for f in sorted((skills.ROOT / "evidence").rglob("skill-receipts.json")):
            got = json.loads(f.read_text(encoding="utf-8"))
            self.assertTrue(got["receipts"], f)
            for r in got["receipts"]:
                self.assertEqual(skills.check(r, got["registry"]), r["problems"], f)
                self.assertEqual([p for p in r["problems"] if "not loaded" not in p], [], f)


if __name__ == "__main__":
    unittest.main()
