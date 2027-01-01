import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from jarvis.diagnostics import diagnose
from tests.test_diagnostics import run, task


class DiagnoseCommand(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.file = Path(directory.name) / "snapshot.json"

    def invoke(self, *options):
        return subprocess.run(
            [sys.executable, "-m", "jarvis.diagnose", str(self.file), *options],
            env={**os.environ, "PYTHONIOENCODING": "ascii:strict"},
            capture_output=True, text=True, encoding="ascii",
        )

    def check_snapshot(self, snapshot, status, expected):
        self.file.write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")
        text = self.invoke()
        self.assertEqual((text.returncode, text.stderr), (status, ""))
        self.assertEqual(text.stdout, expected + "\n")
        data = self.invoke("--json")
        self.assertEqual((data.returncode, data.stderr), (status, ""))
        self.assertEqual(json.loads(data.stdout), diagnose(snapshot))

    def test_mixed(self):
        snapshot = {"tasks": [
            task("z", title="Build"),
            task("b", status="done"),
            task("a", title="Ship", parents=["done", "stop"], runs=[run(None)]),
            task("done", objective=False, status="done", runs=[run(None)]),
            task("stop", objective=False, status="blocked", runs=[run("old"), run("Retry")]),
            None,
        ]}
        self.check_snapshot(snapshot, 1, (
            "step-blocked: Ship (1/2 steps, 4 attempts)\n"
            "  Retry\n"
            "waiting: Build (0/0 steps, 0 attempts)\n"
            "1 unreadable tasks were skipped"
        ))

    def test_clear(self):
        for tasks in ([], [task("a", status="done")]):
            with self.subTest(tasks=tasks):
                self.check_snapshot({"tasks": tasks}, 0, "Nothing is stuck.")
        self.check_snapshot({"tasks": [None]}, 0, "1 unreadable tasks were skipped")

    def test_hostile_unicode(self):
        raw = "\x1b[31mé\ue000\x1b[0m\r\nfake " + "secret" * 8
        snapshot = {"tasks": [
            task("a", title=raw, status="blocked", runs=[run(raw + " " + "!" * 200)])
        ]}
        self.check_snapshot(snapshot, 1, (
            r"blocked: \xe9\ue000 fake [redacted] (0/0 steps, 1 attempts)" "\n"
            r"  \xe9\ue000 fake [redacted] " + "!" * 180 + r"\u2026"
        ))

    def test_errors(self):
        invalid = json.dumps({"tasks": [task("a")], "rejected_plans": None})
        malformed_utf8 = b'{"tasks": [], "extra": "\xed\xa0\x80"}'
        for content in (None, "{", "{}", '{"tasks": {}}', '{"tasks":[NaN]}', invalid,
                        json.dumps({"tasks": [task("o")], "rejected_plans": {"o": "retry"}}),
                        '{"tasks": [], "rejected_plans": null}',
                        malformed_utf8, "directory"):
            if content == "directory":
                self.file.unlink()
                self.file.mkdir()
            elif isinstance(content, bytes):
                self.file.write_bytes(content)
            elif content is not None:
                self.file.write_text(content, encoding="utf-8")
            for options in ((), ("--json",)):
                with self.subTest(content=content, options=options):
                    result = self.invoke(*options)
                    self.assertEqual((result.returncode, result.stdout), (2, ""))
                    self.assertEqual(len(result.stderr.splitlines()), 1)
                    self.assertNotIn("Traceback", result.stderr)
