from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO, TextIOWrapper
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import call, patch

from jarvis import report
from jarvis.client import GatewayError


class Render(unittest.TestCase):
    def test_sections_and_newest_details(self):
        tasks = [
            {"status": "done", "title": "Ship", "accepted_head": "abcdef123456"},
            {"status": "running", "title": "Build"},
            {"status": "blocked", "title": "Deploy", "runs": [
                {"id": 1, "summary": "old"}, {"id": 2, "summary": "Need access\r\nMore detail"}]},
            {"status": "review", "title": "Check"},
            {"status": "ready", "title": "Start"},
            {"status": "todo", "title": "Plan"},
            {"status": "triage", "title": "Sort"},
            {"status": "archived", "title": "Old"},
        ]
        lessons = [{"lesson": f"Lesson {i}"} for i in range(6, 0, -1)]
        self.assertEqual(report.render(tasks, lessons), """## Needs you
- Deploy (Need access)

## In progress
- Build (running)
- Check (review)
- Start (ready)
- Plan (todo)
- Sort (triage)

## Accepted
- Ship (abcdef1)

## Lessons
- Lesson 6
- Lesson 5
- Lesson 4
- Lesson 3
- Lesson 2""")

    def test_missing_details_and_empty_sections(self):
        tasks = [
            {"status": "blocked", "title": "No run", "runs": []},
            {"status": "blocked", "title": "No summary", "runs": [{}]},
            {"status": "blocked", "title": "Blank", "runs": [{"summary": "\nLater"}]},
            {"status": "done", "title": "No head", "accepted_head": None},
        ]
        self.assertEqual(report.render(tasks, []), """## Needs you
- No run (summary unavailable)
- No summary (summary unavailable)
- Blank (summary unavailable)

## Accepted
- No head (head unavailable)""")

    def test_triage_after_a_block_needs_the_owner(self):
        tasks = [{"status": "triage", "title": "Deploy", "runs": [{"outcome": "blocked", "summary": "needs a login"}]}]
        self.assertEqual(report.render(tasks, []), "## Needs you\n- Deploy (needs a login)")

    def test_empty(self):
        for tasks in ([], [{"status": "cancelled", "title": "Ignore"}]):
            self.assertEqual(report.render(tasks, []), "There is nothing to report.")

    def test_untrusted_fields_stay_on_one_line(self):
        tasks = [{
            "status": "blocked",
            "title": "\x1b[31mFix\x1b[0m\r\n## Fake\x00",
            "runs": [{"summary": "\x9b2J**Wait**\x07\n# Hidden"}],
        }]
        lessons = [{"lesson": "\x1b]0;command\x07Read\u2028# Fake\x1b[2K\x7f <tag>"}]
        self.assertEqual(report.render(tasks, lessons), r"""## Needs you
- Fix \#\# Fake (\*\*Wait\*\*)

## Lessons
- Read \# Fake \<tag\>""")


class CLI(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "operator"
        self.token = "private_token-123"
        self.path.write_text(self.token + "\n", encoding="ascii")
        self.client = self.enterContext(patch.object(report, "Client"))
        self.stdout = self.enterContext(redirect_stdout(StringIO()))
        self.stderr = self.enterContext(redirect_stderr(StringIO()))

    def test_defaults_outside_repository(self):
        default = Path(report.__file__).resolve().parents[1] / ".state/tokens/operator-a"
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.directory.name)
        self.client.return_value.call.side_effect = [{"tasks": []}, {"knowledge": []}, {"records": []}]
        with patch.object(Path, "read_text", autospec=True, return_value=self.token) as read:
            self.assertEqual(report.main([]), 0)
        self.assertEqual(read.call_args.args[0], default)
        self.client.assert_called_once_with("http://127.0.0.1:8787", self.token)
        self.assertEqual(self.stdout.getvalue(), "There is nothing to report.\n")
        self.assertEqual(self.stderr.getvalue(), "")

    def test_overrides_and_project_reads(self):
        self.client.return_value.call.side_effect = [
            {"tasks": [{"id": "a", "status": "blocked"}, {"id": "b", "status": "ready"},
                       {"id": "c", "status": "done"}, {"id": "d", "status": "archived"}]},
            {"status": "blocked", "title": "Wait", "runs": [{"summary": self.token}]},
            {"status": "ready", "title": "Start " + self.token},
            {"status": "done", "title": "Finish", "accepted_head": "123456789"},
            {"knowledge": [{"lesson": self.token}]},
            {"records": [{"id": "l-1", "title": "Wrong now", "status": "disputed"}, {"id": "l-2", "title": "Fine", "status": "verified"}],
             "resolved": [{"id": "o-3", "title": "Repaired"}]},
        ]
        url = "http://localhost:9000"
        self.assertEqual(report.main(["--url", url, "--token-file", str(self.path)]), 0)
        self.client.assert_called_once_with(url, self.token)
        self.assertEqual(self.client.return_value.call.call_args_list,
                         [call("tasks"), call("tasks/a"), call("tasks/b"), call("tasks/c"), call("knowledge"), call("memory")])
        self.assertEqual(self.stdout.getvalue(), """## Needs you
- Wait ([redacted])
- Wrong now (memory l-1 was found wrong: correct, verify or delete it)

## In progress
- Start [redacted] (ready)

## Accepted
- Finish (1234567)
- Repaired (memory o-3: a checker no longer finds this fault; verify it to reopen)

## Lessons
- [redacted]
""")
        self.assertEqual(self.stderr.getvalue(), "")

    def test_strict_cp1252_stdout(self):
        self.client.return_value.call.side_effect = [
            {"tasks": [{"id": "a", "status": "ready"}]},
            {"status": "ready", "title": "Café 工程"},
            {"knowledge": []}, {"records": []},
        ]
        output = BytesIO()
        with TextIOWrapper(output, encoding="cp1252", errors="strict", newline="\n") as stream:
            with redirect_stdout(stream):
                self.assertEqual(report.main(["--token-file", str(self.path)]), 0)
            stream.flush()
            self.assertEqual(output.getvalue(), b"## In progress\n- Caf\xe9 \\u5de5\\u7a0b (ready)\n")
        self.assertEqual(self.stderr.getvalue(), "")

    def test_gateway_failure_after_successful_reads(self):
        self.client.return_value.call.side_effect = [
            {"tasks": [{"id": "a", "status": "ready"}]},
            {"status": "ready", "title": "Start"},
            GatewayError(500, "failure", self.token + "\nTraceback"),
        ]
        self.assertEqual(report.main(["--token-file", str(self.path)]), 1)
        self.assertEqual(self.stdout.getvalue(), "")
        self.assertEqual(self.stderr.getvalue(), "Could not load the project report from the gateway.\n")

    def test_missing_token_file(self):
        self.assertEqual(report.main(["--token-file", str(self.path.with_name(self.token))]), 1)
        self.client.assert_not_called()
        self.assertEqual(self.stdout.getvalue(), "")
        self.assertEqual(self.stderr.getvalue(), "Could not read the operator token file.\n")
