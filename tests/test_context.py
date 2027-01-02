import json, pathlib, subprocess, sys, tempfile, unittest
from unittest import mock

from jarvis import context, recall
from jarvis.memory import tokens

ROOT = pathlib.Path(__file__).resolve().parents[1]
LINE = "- Memory (by relevance): `project`, `shared`; at most 3 records, 500 tokens"


class Structure(unittest.TestCase):
    def test_review_rule_counts_reviews_of_two_commits(self):
        decisions = (ROOT / "docs/DECISIONS.md").read_text(encoding="utf-8")
        self.assertIn("eight reviews of two commits", decisions)

    """The parts of the ICM walk test that a script can do."""
    def test_every_link_and_input_resolves(self):
        r = subprocess.run([sys.executable, "-I", str(ROOT / "_tools/links.py"), "--skip", "originals"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_the_entry_file_routes_and_others_point_to_it(self):
        entry = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertLess(len(entry.splitlines()), 60)
        self.assertLess(tokens(entry), 800)
        self.assertEqual((ROOT / "CLAUDE.md").read_text(encoding="utf-8").strip(), "@AGENTS.md")
        for folder in ("docs", "jarvis", "context", "objectives", "evidence"):
            self.assertTrue((ROOT / folder / "CONTEXT.md").read_text(encoding="utf-8").startswith(f"# {folder} - "))

    def test_every_project_has_its_own_key_and_contracts_that_stay_small(self):
        projects = json.loads((ROOT / "config/projects.json").read_text(encoding="utf-8"))
        self.assertEqual(len({p["key"] for p in projects.values()}), len(projects))
        self.assertNotIn("owner", projects)
        entry = tokens((ROOT / "AGENTS.md").read_text(encoding="utf-8"))
        for project in projects:
            for role in context.STAGES:
                c = context.contract(project, role)
                self.assertTrue(all(f"\n## {part}\n" in c["text"] for part in ("Inputs", "Process", "Outputs", "Check")))
                self.assertLess(entry + tokens(c["text"]) + c["budget"], 2500)      # what is loaded before the task itself


class Recall(unittest.TestCase):
    def test_export_refuses_git_markers_and_unexpected_errors(self):
        root = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        outside = b"fatal: not a git repository (or any of the parent directories): .git\n"
        for marker, error in (("file", outside), ("directory", outside), (None, b"fatal: dubious ownership")):
            folder = root / str(marker)
            (folder / "child").mkdir(parents=True)
            if marker == "file":
                (folder / ".git").write_text("gitdir: elsewhere")
            if marker == "directory":
                (folder / ".git").mkdir()
            result = subprocess.CompletedProcess([], 128, b"", error)
            to = folder / "child/export"
            with mock.patch.object(subprocess, "run", return_value=result), self.assertRaises(SystemExit):
                recall.export(mock.Mock(return_value={"records": []}), to)
            self.assertFalse(to.exists())
        with mock.patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 128, b"", outside)):
            self.assertEqual(recall.export(mock.Mock(return_value={"records": []}), root / "safe"), f"0 records in {root / 'safe'}")

    def test_correct_distinguishes_an_empty_body_from_omission(self):
        root = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / "tokens").mkdir()
        (root / "tokens/operator-a").write_text("test")
        args = ["--state", str(root), "correct", "p-1", "--revision", "1", "--title", "T", "--reason", "x"]
        with mock.patch.object(recall.Client, "call", return_value={"id": "p-1", "status": "verified"}), mock.patch("builtins.print"):
            recall.main(args)
            self.assertNotIn("body", recall.Client.call.call_args.args[1])
            recall.main([*args, "--body", ""])
            self.assertEqual(recall.Client.call.call_args.args[1]["body"], "")


class Contract(unittest.TestCase):
    def read(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp) / "context/p/02_make"
            d.mkdir(parents=True)
            (d / "CONTEXT.md").write_text(text, encoding="utf-8")
            return context.contract("p", "maker", tmp)

    def test_the_memory_line_is_the_permission(self):
        c = self.read(f"# x\n{LINE}\n")
        self.assertEqual((c["kinds"], c["limit"], c["budget"]), (["project", "shared"], 3, 500))

    def test_missing_double_or_excessive_permissions_are_refused(self):
        for text in ("# x\n", f"{LINE}\n{LINE}\n", LINE.replace("shared", "personal"), LINE.replace("500", "9000"), LINE.replace("3 rec", "99 rec")):
            with self.assertRaises(context.NoContract):
                self.read(text)
        with self.assertRaises(context.NoContract):
            context.contract("nobody", "maker")

    def test_only_what_the_contract_names_is_asked_for(self):
        asked = []

        class Gateway:
            def call(self, path, body):
                asked.append((path, body))
                return {"records": [{"id": "p-1", "kind": "project", "status": "verified", "revision": 2, "title": "T", "body": "B"}]}
        text, used = context.load(Gateway(), "jarvis", "maker", "q" * 30000)
        path, body = asked[0]
        self.assertEqual((path, body["limit"], body["budget"], len(body["query"])), ("memory/search", 10, 1000, 20000))
        self.assertNotIn("personal", body["kinds"])
        self.assertIn("- [p-1, project, confirmed] T: B", text)
        self.assertEqual(used["records"], [{"id": "p-1", "revision": 2, "status": "verified"}])


if __name__ == "__main__":
    unittest.main()
