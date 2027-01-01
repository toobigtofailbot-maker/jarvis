import contextlib
import io
import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jarvis.reconcile import reconcile
from tests.test_reconcile import correction, record


class ReconcilePreviewTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.records = Path(directory, "records.json")
        self.corrections = Path(directory, "corrections.json")

    def preview(self, as_json):
        command = [
            sys.executable, "-X", "utf8", "-m", "jarvis.reconcile_preview", "--project", "P",
            "--records", self.records, "--corrections", self.corrections,
        ]
        if as_json:
            command.append("--json")
        return subprocess.run(command, capture_output=True, text=True, encoding="utf-8")

    def check_preview(self, records, corrections, lines, status):
        exports = {
            self.records: json.dumps(records, indent=2).encode(),
            self.corrections: json.dumps(corrections, indent=2).encode(),
        }
        for path, data in exports.items():
            path.write_bytes(data)
        for as_json in (False, True):
            with self.subTest(as_json=as_json):
                result = self.preview(as_json)
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertEqual(result.stderr, "")
                if as_json:
                    self.assertEqual(json.loads(result.stdout), reconcile("P", records, corrections))
                else:
                    self.assertEqual(result.stdout.splitlines(), [
                        *lines, "Preview only. Nothing was changed.",
                    ])
                for path, data in exports.items():
                    self.assertEqual(path.read_bytes(), data)

    def test_empty(self):
        self.check_preview([], [], [], 0)

    def test_text_preview_with_stringio(self):
        self.records.write_bytes(b"[]")
        self.corrections.write_bytes(b"[]")
        argv = [
            "jarvis.reconcile_preview", "--project", "P",
            "--records", str(self.records), "--corrections", str(self.corrections),
        ]
        with patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(SystemExit) as exit_status:
                runpy.run_module("jarvis.reconcile_preview", run_name="__main__")
        self.assertEqual(exit_status.exception.code, 0)
        self.assertEqual(output.getvalue(), "Preview only. Nothing was changed.\n")

    def test_active_display_only(self):
        lesson = "one\n two\tthree\x00\x7f\x1b[31mred\x1b[0m\x9b2K!\x1b]0;title\x07"
        self.check_preview(
            [record("A\rB", lesson)], [],
            ["Will be true", "A B: one two threered!"], 0,
        )

    def test_control_inside_color_sequence(self):
        self.check_preview(
            [record("A", "a\x1b[3\x001mb")], [], ["Will be true", "A: ab"], 0,
        )
        self.check_preview(
            [record("A", "a\x1b\x00[31mred\x1b[0mb")], [], ["Will be true", "A: aredb"], 0,
        )

    def test_control_after_escape_intermediate(self):
        self.check_preview(
            [record("A", "a\x1b(\x00Bb")], [], ["Will be true", "A: ab"], 0,
        )

    def test_lone_surrogate(self):
        self.check_preview(
            [record("A", "\ud800")], [], ["Will be true", "A: ?"], 0,
        )

    def test_chain_removals_and_rejections(self):
        records = [
            record("Z", "deleted-secret"), record("A", "corrected-secret"),
            record("C", "FINAL"), record("B", "keep"),
        ]
        corrections = [
            correction("foreign", "A", 5, project="Q"),
            correction("second", "A", 3, "final"),
            correction("D", "Z", 2, kind="delete"),
            correction("first", "A", 2),
            correction("first", "A", 4),
            correction("stale", "A", 3),
            {},
        ]
        self.check_preview(records, corrections, [
            "Will be true", "A: final", "B: keep",
            "Will be removed", "C: duplicate-of by A", "Z: deleted by D",
            "Rejected corrections", "null: malformed", "first: duplicate",
            "foreign: other-project", "stale: stale",
        ], 1)

    def test_invalid_exports(self):
        for path in (self.records, self.corrections):
            self.records.write_bytes(b"[]")
            self.corrections.write_bytes(b"[]")
            path.unlink()
            for data in (None, b"[", b"{}", b"[NaN]", b"[Infinity]", b"[-Infinity]"):
                if data is not None:
                    path.write_bytes(data)
                self.check_error(path, data)
        self.corrections.write_bytes(b"[]")
        self.records.write_bytes(b"[{}]")
        self.check_error(self.records, b"[{}]")

    def check_error(self, path, data):
        for as_json in (False, True):
            with self.subTest(path=path, data=data, as_json=as_json):
                result = self.preview(as_json)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertEqual(len(result.stderr.splitlines()), 1)
                self.assertNotIn("Traceback", result.stderr)
