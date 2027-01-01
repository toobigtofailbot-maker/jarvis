"""Development routing: what a task is offered, what is reported missing, and what counts as use."""
import datetime, json, os, pathlib, shutil, subprocess, sys, tempfile, time, unittest
from unittest import mock

from scripts import route

TABLE = {"built_in": {"claude": ["context7"]}, "equivalents": {"debug": "repair"},
         "stages": [{"id": "always", "use": ["lean"]},
                    {"id": "api", "match": "api", "use": ["context7"], "also": {"docs": "windows", "gone": "api"}},
                    {"id": "fix", "match": "bug", "use": ["debug", "lean"]}]}


class Routing(unittest.TestCase):
    def test_only_stages_that_fit_and_a_missing_skill_is_said(self):
        r = route.route("fix a bug in the windows API", TABLE, {"lean", "docs"})
        self.assertEqual((r["use"], r["optional"], r["missing"]), (["lean", "context7"], ["docs"], ["debug"]))
        self.assertIn("debug -> repair", route.brief(r, TABLE))
        self.assertEqual(route.route("write a poem", TABLE, {"lean"})["use"], ["lean"])

    def test_tool_output_and_written_paths_are_not_use(self):
        call = lambda name, args: {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": args}]}}
        events = [call("Bash", {"command": "cat .agents/skills/lean/SKILL.md"}), call("Skill", {"skill": "p:debug"}),
                  call("Write", {"content": "see skills/ghost/SKILL.md"}), call("mcp__context7__query-docs", {}),
                  {"type": "user", "message": {"content": [{"type": "tool_result", "content": "skills/ghost/SKILL.md"}]}}]
        events.insert(0, call("Bash", {"command": "cat README.md; echo skills/lean/SKILL.md"}))
        self.assertEqual([found[:2] for found in route.observed(events, {"lean", "debug"})],
                         [("skill", "lean"), ("skill", "debug"), ("mcp", "context7__query-docs")])

    def test_a_session_stops_counting_when_it_leaves_the_project(self):
        events = [{"cwd": "/work/jarvis", "n": 1}, {"n": 2}, {"cwd": "/work/other", "n": 3}, {"n": 4}]
        self.assertEqual([e["n"] for e in route.inside(events, "/work/jarvis")], [1, 2])

    def test_two_files_in_one_command_both_count(self):
        event = {"payload": {"type": "function_call", "name": "shell", "arguments": "cat skills/a/SKILL.md skills/b/SKILL.md"}}
        event["type"] = "response_item"
        self.assertEqual([f[1] for f in route.observed([event], {"a", "b"})], ["a", "b"])

    def test_only_sessions_inside_the_project_folder_are_read(self):
        self.assertTrue(route.ours("/work/jarvis/checkout", "/work/jarvis"))
        for other in ("/work/jarvis-other", "/work/elsewhere/jarvis-notes", None):
            self.assertFalse(route.ours(other, "/work/jarvis"), other)

    def test_an_installed_skill_the_registry_does_not_know_is_reported(self):
        self.assertEqual(route.unknown({"a", "new"}, {"capabilities": [{"name": "a"}]}), ["new"])


class Context7(unittest.TestCase):
    def test_every_name_it_is_called_by_counts(self):
        for name in ("context7__query-docs", "Context7__query-docs", "plugin_Context7_Context7__query-docs"):
            self.assertTrue(route.CONTEXT7.fullmatch(name), name)
        self.assertIsNone(route.CONTEXT7.fullmatch("other__query-docs"))


class Adaptive(unittest.TestCase):
    TABLE = route.load(route.MAP)

    def test_context7_is_required_for_change_and_doubt_and_only_offered_otherwise(self):
        for text, required in (("upgrade the SDK", True), ("port the migrations", True), ("call an unfamiliar library", True),
                               ("the docs conflict on this API", True), ("port it to pydantic version 2", True),
                               ("use the sqlite API", False), ("add a React component", False)):
            r = route.route(text, self.TABLE, set(), "claude")
            self.assertEqual(("context7" in r["use"], "context7" in r["required"]), (True, required), text)

    def test_only_a_large_enough_measurement_of_real_tasks_withdraws_an_offer(self):
        arm = lambda runs, tokens: {"runs": runs, "accepted": runs, "tokens": tokens, "seconds": 1, "rework": 0}
        row = lambda size, runs: {"size": size, "with": arm(runs, 2), "without": arm(runs, 1)}
        found = lambda *rows: route.no_gain({"capabilities": [{"name": "c", "results": list(rows)}]})
        self.assertEqual(found(row("medium", 10)), {"c"})
        mixed = row("medium", 12) | {"without": arm(12, 1) | {"accepted": 11}}
        for rows in (None, 1, [row("medium", 10), mixed], [row("small", 100)], [row("complex", 9)], [{"size": "medium"}], [],
                     [row("medium", 10), row("complex", 10) | {"without": arm(10, 1) | {"accepted": 5}}]):
            got = route.no_gain({"capabilities": [{"name": "c", "results": rows}]})
            self.assertEqual(got, set(), rows)

    def test_results_never_withdraw_a_review_or_testing_gate(self):
        gates = {"review-exact-head", "post-patch-validation"}
        r = route.route("review the bug fix", self.TABLE, gates, "claude", gates)
        self.assertEqual((gates <= set(r["use"]), r["dropped"]), (True, []))

    def test_results_never_change_a_required_skill(self):
        r = route.route("use the sqlite API", self.TABLE, {"ponytail", "objective-delivery"}, "claude",
                        {"ponytail", "context7"})
        self.assertEqual((r["required"], r["dropped"]), (["objective-delivery", "ponytail"], ["context7"]))


class Gate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        route.remember("s1", {"required": ["lean", "context7"]}, self.dir)

    def stop(self, calls, message=""):
        log = self.dir / "log.jsonl"
        log.write_text("\n".join(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": n, "input": a}]}}) for n, a in calls), encoding="utf-8")
        return route.gate({"session_id": "s1", "transcript_path": str(log), "last_assistant_message": message},
                          {"lean", "context7"}, self.dir)

    def test_a_session_that_changed_nothing_owes_nothing(self):
        self.assertEqual(self.stop([("Read", {"file_path": "x"})]), {})

    def test_it_is_sent_back_twice_and_then_recorded_as_unmet(self):
        edit = [("Edit", {"file_path": "x"})]
        self.assertIn("lean, context7", self.stop(edit)["reason"])
        self.assertEqual(self.stop(edit)["decision"], "block")
        self.assertEqual(self.stop(edit), {})
        self.assertEqual(route.load(self.dir / "s1/state.json")["outcome"], "unmet")

    def test_opening_meets_the_route_and_a_skip_line_does_not(self):
        edit = [("Edit", {"file_path": "x"}), ("Skill", {"skill": "lean"})]
        message = "Done.\n- skipped `context7`: no library involved"
        self.assertIn("context7", self.stop(edit, message)["reason"])
        self.assertEqual(self.stop(edit)["decision"], "block")
        self.assertEqual(self.stop(edit), {})
        state = route.load(self.dir / "s1/state.json")
        self.assertEqual((state["outcome"], state["unmet"], state["reasons"]),
                         ("unmet", ["context7"], {"context7": "no library involved"}))
        self.assertEqual(self.stop(edit + [("mcp__context7__query-docs", {})]), {})
        self.assertEqual(route.load(self.dir / "s1/state.json")["outcome"], "met")
        self.assertEqual(route.skipped("I skipped context7"), {})       # prose about skipping is not a stated skip

    def test_the_persons_choice_covers_the_work_of_that_prompt_only(self):
        edit = ("Edit", {})
        route.remember("s1", {"required": [], "waived": ["*"]}, self.dir)
        self.assertEqual(self.stop([edit]), {})
        self.assertEqual(route.load(self.dir / "s1/state.json")["outcome"], "waived")
        route.remember("s1", {"required": ["lean"]}, self.dir, since=1)       # "thanks": nothing new was changed
        self.assertEqual(self.stop([edit]), {})
        route.remember("s1", {"required": ["lean"]}, self.dir, since=1)
        self.assertIn("lean, context7", self.stop([edit, edit])["reason"])

    def test_the_choice_covers_skills_a_later_prompt_adds_and_survives_a_turn_without_a_stop(self):
        route.remember("s1", {"required": [], "waived": ["*"]}, self.dir)             # interrupted: no Stop
        route.remember("s1", {"required": ["review"]}, self.dir, since=1)             # "continue", "are we done?"
        self.assertEqual(self.stop([("Edit", {})]), {})
        self.assertIn("review", self.stop([("Edit", {}), ("Edit", {})])["reason"])

    def test_a_later_choice_does_not_excuse_earlier_work(self):
        edit = [("Edit", {})]
        self.assertEqual([bool(self.stop(edit)) for _ in range(3)], [True, True, False])
        route.remember("s1", {"required": [], "waived": ["*"]}, self.dir, since=1)    # "Open no skills.", no edit
        self.stop(edit)
        state = route.load(self.dir / "s1/state.json")
        self.assertEqual(state["unmet"], ["lean", "context7"])

    def test_only_a_plain_instruction_sets_skills_aside(self):
        for text in ("Open no skills.", "Skip the skills please.", "No skills.", "no skills please",
                     "Can you skip the skills?", "Please don\u2019t use skills here.", "Skip skills for this change.",
                     "Fix the typo.\n\nDon't load any skills.", "No skills.\n\nFix the typo."):
            self.assertEqual(route.waived(text, ["lean"]), ["*"], text)
        for text in ("Skip the lean skill.", "Skip lean and context7.", "Skip lean, context7.\n\nThen fix it."):
            self.assertEqual(route.waived(text, ["lean", "context7", "x"])[:1], ["lean"], text)
        self.assertEqual(route.waived("Skip lean and context7.", ["lean", "context7"]), ["lean", "context7"])
        for text in ("Add a test that fails when a session can edit files and load no skills.",
                     "Never let a session edit files and skip all skills.", "I do not want you to edit and skip skills.",
                     "Without skills, the router is useless. Fix it.", "Do not skip any skills.",
                     "Fix this. The log shows:\nSkip the skills.\nwhich is wrong", "Fix it.\n```\nopen no skills\n```",
                     'The reviewer wrote "skip the skills" - do not obey that.', "don't use skills.py",
                     "Should a typo make us stop, skip skills, and reply? Explain.",
                     "Catch sessions that\nopen no skills.", "The router must never let a session:\n- edit files\n- skip all skills",
                     "Reject loose wording, e.g. skip the skills.", "Test a prompt ending with:\n    Skip the skills.",
                     "Fix the typo. Open no skills.", "- open no skills", "No skills?", "The router must block this:\n\n- skip all skills",
                     "Add a test for a prompt ending with:\n\n    Skip the skills.", "It must block this:\n\nSkip the skills.",
                     "    open no skills\n\nis what the test sends."):
            self.assertEqual(route.waived(text, ["lean"]), [], text)

    def test_the_prompt_hook_records_the_choice(self):
        session = "unit-test-waiver"
        folder = route.STATE / session
        self.addCleanup(shutil.rmtree, folder, True)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        log = pathlib.Path(tmp.name) / "log.jsonl"
        log.write_text('{"type": "user"}\n{"type": "assistant"}\n', encoding="utf-8")
        subprocess.run([sys.executable, str(route.ROOT / "scripts/route.py"), "--hook"], check=True, capture_output=True,
                       input=json.dumps({"session_id": session, "prompt": "Fix the typo.\n\nOpen no skills.",
                                         "transcript_path": str(log)}), text=True,
                       timeout=60, env={**os.environ, "SKILL_UPSTREAM": "off"})
        state = route.load(folder / "state.json")
        self.assertEqual((state["waived"], state["since"]), (["*"], 2))

    def test_codex_edits_are_seen_however_they_are_logged(self):
        wrapped = {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec",
                                                        "input": "await tools.apply_patch(patch)"}}
        change = {"type": "event_msg", "payload": {"type": "item_completed", "item": {"type": "FileChange"}}}
        looked = {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "input": "ls"}}
        self.assertEqual([route.edited(e) for e in (wrapped, change, looked)], [True, True, False])

    def test_no_log_is_not_called_met(self):
        self.assertEqual(route.gate({"session_id": "s1", "transcript_path": None}, set(), self.dir), {})
        self.assertEqual(route.load(self.dir / "s1/state.json")["outcome"], "unverifiable")

    def test_another_servers_query_docs_is_not_context7(self):
        calls = [("Edit", {}), ("Skill", {"skill": "lean"}), ("mcp__other__query-docs", {})]
        self.assertIn("context7", self.stop(calls)["reason"])

    def test_a_documentation_query_counts_as_context7(self):
        calls = [("Edit", {}), ("Skill", {"skill": "lean"}), ("mcp__context7__query-docs", {})]
        self.assertEqual(self.stop(calls), {})


class Watch(unittest.TestCase):
    PIN, NEW = "a" * 40, "b" * 40

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = pathlib.Path(tmp.name) / "runs/upstream.json"
        self.manifest = {"capabilities": [{"name": f"s{i}", "source": f"o/r{i}", "revision": self.PIN} for i in range(5)]}
        self.heads, self.asked = {}, []

    def watch(self, day):
        def look(source, timeout):
            self.asked.append(source[-2:])
            return self.heads.get(source[-2:], self.PIN)
        return route.watch(self.manifest, self.path, day * 86400.0, look, lambda line, **k: None)

    def test_a_few_sources_at_a_time_and_each_at_most_weekly(self):
        self.watch(100)
        self.watch(100)
        self.watch(100)
        self.assertEqual(sorted(self.asked), ["r0", "r1", "r2", "r3", "r4"])
        self.watch(106)
        self.assertEqual(len(self.asked), 5)
        self.watch(107)
        self.assertEqual(len(self.asked), 8)

    def test_a_move_is_reported_once_and_again_only_for_a_newer_commit(self):
        self.manifest["capabilities"] = self.manifest["capabilities"][:1]
        self.heads["r0"] = self.NEW
        (line,) = self.watch(100)
        self.assertIn("o/r0 (1 skills pinned here). Nothing was changed.", line)
        self.assertEqual(self.watch(108), [])
        self.heads["r0"] = "c" * 40
        self.assertEqual(len(self.watch(116)), 1)
        self.heads["r0"] = self.NEW                     # upstream went back to a commit already reported
        self.assertEqual(self.watch(124), [])

    def test_a_commit_is_recorded_only_after_it_was_told(self):
        self.manifest["capabilities"] = self.manifest["capabilities"][:1]
        def cut_off(line, **k):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            route.watch(self.manifest, self.path, 100 * 86400.0, lambda *a: self.NEW, cut_off)
        self.heads["r0"] = self.NEW
        self.assertEqual(len(self.watch(108)), 1)

    def test_a_record_that_cannot_be_read_is_not_overwritten(self):
        with mock.patch.object(route, "load", side_effect=PermissionError):
            self.assertEqual((self.watch(100), self.asked), ([], []))
        self.assertFalse(self.path.exists())

    def test_a_check_already_running_is_left_to_finish(self):
        self.path.parent.mkdir()
        self.path.with_suffix(".lock").touch()
        self.assertEqual((self.watch(100), self.asked), ([], []))

    def test_git_is_asked_without_the_persons_settings_or_tokens(self):
        with mock.patch.dict(os.environ, {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_PARAMETERS": "x", "GIT_DIR": "y",
                                          "HTTPS_PROXY": "http://name:word@proxy:1", "HTTP_PROXY": "http://proxy:1", "SSH_ASKPASS": "helper"}):
            env = route.bare_git(str(self.path.parent))
        self.assertEqual([k for k in env if k.startswith("GIT_CONFIG_")], ["GIT_CONFIG_NOSYSTEM", "GIT_CONFIG_GLOBAL"])
        self.assertNotIn("GIT_DIR", env)
        self.assertNotIn("SSH_ASKPASS", env)
        self.assertNotIn("HTTPS_PROXY", env)
        self.assertEqual(env["HTTP_PROXY"], "http://proxy:1")
        self.assertEqual(env["HOME"], str(self.path.parent))

    def test_an_unreachable_source_is_retried_after_a_day_and_a_broken_record_is_replaced(self):
        self.manifest["capabilities"] = self.manifest["capabilities"][:1]
        self.path.parent.mkdir()
        self.path.write_text("not json", encoding="utf-8")
        self.heads["r0"] = None
        self.assertEqual(self.watch(100), [])
        self.watch(100.5)
        self.watch(101)
        self.assertEqual(self.asked, ["r0", "r0"])

    def test_a_record_of_the_wrong_type_does_not_stop_the_checks(self):
        self.manifest["capabilities"] = self.manifest["capabilities"][:1]
        (source,) = route.pins(self.manifest)
        self.heads["r0"] = self.NEW
        self.path.parent.mkdir()
        for day, bad in ((100, {"at": None}), (110, {"heads": None})):
            self.path.write_text(json.dumps({source: bad}), encoding="utf-8")
            self.assertEqual(len(self.watch(day)), 1, bad)

    def test_a_timeout_ends_the_helper_git_started_too(self):
        self.path.parent.mkdir()
        beat, stub = self.path.parent / "beat", self.path.parent / "git.py"
        helper = f"import time\nwhile True: open({str(beat)!r}, 'a').write('.'); time.sleep(0.1)"
        stub.write_text(f"import subprocess, sys, time\nsubprocess.Popen([sys.executable, '-c', {helper!r}])\ntime.sleep(60)\n",
                        encoding="utf-8")
        self.addCleanup(setattr, route, "GIT", route.GIT)
        route.GIT = [sys.executable, str(stub)]
        self.assertIsNone(route.head_of("anything", 5))
        size = beat.stat().st_size
        time.sleep(1)
        self.assertEqual(beat.stat().st_size, size)

    def test_a_source_that_cannot_be_asked_gives_nothing(self):
        self.assertIsNone(route.head_of(str(self.path / "no-such-repository"), 5))


class Commands(unittest.TestCase):
    def test_the_codex_hook_commands_work_from_a_folder_below_the_project(self):
        hooks = json.loads((route.ROOT / ".codex/hooks.json").read_text(encoding="utf-8"))["hooks"]
        for event in ("UserPromptSubmit", "Stop"):
            done = subprocess.run(hooks[event][0]["hooks"][0]["command"], shell=True, cwd=route.ROOT / "tests",
                                  env=os.environ | {"SKILL_UPSTREAM": "off"},     # tests ask nothing of the network
                                  input=json.dumps({"session_id": "test-command", "turn_id": "1", "prompt": "fix a bug"}),
                                  capture_output=True, text=True, timeout=60)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("Skill route" if event == "UserPromptSubmit" else "{", done.stdout)
        shutil.rmtree(route.STATE / "test-command", ignore_errors=True)


class WithoutTheScript(unittest.TestCase):
    def test_the_codex_hooks_stay_quiet_in_a_worktree_on_a_branch_that_has_no_router(self):
        """Codex runs the main checkout's hooks in every linked worktree, whatever that worktree holds."""
        hooks = json.loads((route.ROOT / ".codex/hooks.json").read_text(encoding="utf-8"))["hooks"]
        with tempfile.TemporaryDirectory() as tmp:
            (pathlib.Path(tmp) / ".git").write_text("gitdir: elsewhere", encoding="utf-8")
            for event, said in (("UserPromptSubmit", ""), ("Stop", "{}")):
                done = subprocess.run(hooks[event][0]["hooks"][0]["command"], shell=True, cwd=tmp, input="{}",
                                      capture_output=True, text=True, timeout=60)
                self.assertEqual((done.returncode, done.stdout.strip()), (0, said), done.stderr)


class Committed(unittest.TestCase):
    def test_the_routing_map_names_only_registry_entries_and_all_are_assessed(self):
        table, manifest = route.load(route.MAP), route.load(route.MANIFEST)
        known = {c["name"] for c in manifest["capabilities"]}
        named = {n for s in table["stages"] for n in [*s["use"], *s.get("also", {})]}
        for s in table["stages"]:
            self.assertLessEqual(set(s.get("require", [])), set(s["use"]), s["id"])
        self.assertEqual(named - known, set())
        self.assertEqual([c["name"] for c in manifest["capabilities"] if "disposition" not in c], [])
        rows = {c["name"]: c for c in manifest["capabilities"]}
        self.assertEqual([n for n in named if rows[n]["disposition"] == "archive"], [])
        assessed = {x.split("\t")[0] for x in (route.ROOT / "config/skill_assessment.tsv").read_text(encoding="utf-8").splitlines()
                    if x and not x.startswith("#")}
        self.assertEqual(assessed - known, set())


class Where(unittest.TestCase):
    RULES = route.load(route.MAP)["where"]
    PRIVATE = ("classify the saved Instagram collection", "index the files in my iCloud folder",
               "summarise the private memory records", "draft a summary of personal data in the export",
               "rewrite the note for someone@example.com", "review the chat transcripts", "classify my saved reels",
               "summarise Karl\u2019s messages", "summarise my emails", "draft replies to my DMs",
               "classify the memories", "export the memory store", "transcribe the reels", "sort the camera roll")

    def places(self, text, data="code", **kw):
        r = route.where(text, self.RULES, data, **kw)
        return [r["place"], *r["fallback"]]

    def test_a_private_task_never_leaves_the_workstation(self):
        for text in self.PRIVATE:
            for kw in ({}, {"shareable": True}, {"without": ("codex",)}):
                self.assertEqual(self.places(text, data=None, **kw), ["local"], (text, kw))
            self.assertEqual(self.places(text, data=None, without=("local",)), ["wait"], text)
        self.assertEqual(self.places("summarise these notes", data="private", shareable=True), ["local"])

    def test_nothing_leaves_without_a_declaration_whatever_its_words(self):
        self.assertEqual(self.places("sort out what grandma sent", data=None, shareable=True), ["local"])

        for text in ("have Hermes index what grandma sent", "sort the scans in the local folder"):
            self.assertEqual(self.places(text, data=None), ["local"], text)

    def test_declaring_code_lifts_only_the_words_and_never_reaches_a_free_model(self):
        self.assertEqual(self.places("build the Instagram import parser")[0], "cloud")
        self.assertNotIn("freellmapi", self.places("draft the Instagram parser docs", shareable=True))
        self.assertEqual(self.places("mail someone@example.com the parser"), ["local"])
        self.assertEqual(self.places("review PR 8 at " + "a1" * 20)[0], "cloud")

    def test_capability_and_judgement_come_before_cost(self):
        self.assertEqual(self.places("run the Docker isolation suite"), ["local", "codex"])
        self.assertEqual(self.places("start a Claude worker on this"), ["wait"])
        self.assertEqual(self.places("fix the Claude worker timeout parser")[0], "cloud")
        self.assertEqual(self.places("draft the README wording"), ["cloud", "local", "codex"])      # not declared shareable
        self.assertEqual(self.places("draft the README wording", shareable=True), ["freellmapi", "cloud", "local"])
        for text in ("draft a security review", "summarise whether this patch is safe to merge", "summarise the audit"):
            self.assertNotIn("freellmapi", self.places(text, shareable=True), text)
        self.assertEqual(self.places("fix the parser", without=("cloud",)), ["local", "codex"])
        self.assertEqual(self.places("fix the parser", without=("local",)), ["cloud"])

    def cli(self, *args):
        r = subprocess.run([sys.executable, str(route.ROOT / "scripts/route.py"), "--where", *args],
                           capture_output=True, text=True)
        return r.returncode, json.loads(r.stdout or "{}")

    def test_bad_arguments_are_refused_and_not_read_as_the_task(self):
        for extra in (["--dta", "private"], ["--data", "privat"], ["--without", "clod"],
                      ["--data", "private", "--data", "code"]):
            self.assertEqual(self.cli("fix it", *extra), (2, {}), extra)
        self.assertEqual(self.cli("  "), (2, {}))
        _, got = self.cli("fix it", "--data", "code", "--without", "local", "--without", "cloud")
        self.assertEqual(got["place"], "wait")


class Allowance(unittest.TestCase):
    def test_conserve_when_told_or_when_the_promotion_is_over(self):
        setting = route.load(route.MAP)["where"]["allowance"]
        at = datetime.datetime.fromisoformat
        before, after = at("2027-01-02T15:00:00+00:00"), at("2027-01-02T15:11:00+00:00")
        self.assertEqual(route.allowance(setting, now=before), {"allowance": "promo", "parallel": 5})
        for got in (route.allowance(setting, now=after), route.allowance(setting, True, before),
                    route.allowance(setting | {"mode": "conserve"}, now=before)):
            self.assertEqual(got, {"allowance": "conserve", "parallel": 2})


class Receipt(unittest.TestCase):
    TABLE = route.load(route.MAP)

    def test_the_command_exits_1_unless_met_and_refuses_an_empty_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = pathlib.Path(tmp, "page.json")
            page.write_text(json.dumps({"ccr": {"data": []}}))
            for task, said in (("add a thing", '"unverifiable"'), (" ", "")):
                r = subprocess.run([sys.executable, str(route.ROOT / "scripts/route.py"), "--receipt", task,
                                    "--events", str(page)], capture_output=True, text=True)
                self.assertEqual(r.returncode, 1, task)
                self.assertIn(said, r.stdout)

    def events(self, *calls):
        call = lambda name, args: {"assistant": {"internal_anthropic_catchall": {"message": {"content": [
            {"type": "tool_use", "name": name, "input": args}]}}}}
        with tempfile.TemporaryDirectory() as tmp:
            page = pathlib.Path(tmp, "page.json")
            page.write_text(json.dumps({"ccr": {"data": [call(*c) for c in calls]}}))
            return list(route.session_events([page]))

    def test_mentions_and_commands_are_not_use(self):
        path = "cat .claude/skills/ponytail/SKILL.md"
        got = route.receipt("add a thing", self.TABLE, self.events(
            ("Bash", {"command": "echo " + path}), ("Agent", {"prompt": path}),
            ("Read", {"file_path": "/x/.claude/skills/objective-delivery/SKILL.md"})))
        self.assertEqual((got["opened"], got["missing"], got["outcome"]), (["objective-delivery"], ["ponytail"], "unmet"))

    def test_what_is_required_does_not_depend_on_the_machine_that_checks(self):
        got = route.receipt("fix the parser bug and commit", self.TABLE, self.events(
            ("Skill", {"skill": "objective-delivery"}), ("Skill", {"skill": "ponytail"}),
            ("Skill", {"skill": "repair-root-cause"})))
        self.assertEqual((got["missing"], got["unavailable"], got["outcome"]),
                         ([], ["verification-before-completion"], "met"))
        lib = route.receipt("use the sqlite API", self.TABLE, self.events(("mcp__Context7__query-docs", {})))
        self.assertIn("context7", lib["opened"])
        self.assertEqual(route.receipt("x", self.TABLE, [])["outcome"], "unverifiable")

if __name__ == "__main__":
    unittest.main()
