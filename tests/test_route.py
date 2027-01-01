"""Development routing: what a task is offered, what is reported missing, and what counts as use."""
import json, unittest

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


class Committed(unittest.TestCase):
    def test_the_routing_map_names_only_registry_entries_and_all_are_assessed(self):
        table, manifest = route.load(route.MAP), route.load(route.MANIFEST)
        known = {c["name"] for c in manifest["capabilities"]}
        named = {n for s in table["stages"] for n in [*s["use"], *s.get("also", {})]}
        self.assertEqual(named - known, set())
        self.assertEqual([c["name"] for c in manifest["capabilities"] if "disposition" not in c], [])
        rows = {c["name"]: c for c in manifest["capabilities"]}
        self.assertEqual([n for n in named if rows[n]["disposition"] == "archive"], [])
        assessed = {x.split("\t")[0] for x in (route.ROOT / "config/skill_assessment.tsv").read_text(encoding="utf-8").splitlines()
                    if x and not x.startswith("#")}
        self.assertEqual(assessed - known, set())


if __name__ == "__main__":
    unittest.main()
