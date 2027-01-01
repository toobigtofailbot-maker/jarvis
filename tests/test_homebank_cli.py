import contextlib
import io
import json
import os
import pathlib
import tempfile
import unittest

from experiments.cli_anything import homebank_cli as hb


def run(*argv):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            hb.main(list(map(str, argv)))
        code = 0
    except SystemExit as e:
        code = e.code
    return code, json.loads(out.getvalue())


class HomeBank(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = pathlib.Path(d.name)
        self.file = self.dir / "w.xhb"
        run("new", self.file, "--account", "Bank", "--initial", "100")

    def test_header_is_the_one_the_app_accepts(self):
        self.assertTrue(self.file.read_bytes().startswith(b'<?xml version="1.0"?>\n<homebank '))

    @unittest.skipIf(os.name == "nt", "POSIX permissions")
    def test_a_rewrite_keeps_the_file_readable_by_the_same_people(self):
        os.chmod(self.file, 0o640)
        run("add", self.file, "--account", "Bank", "--amount=-1")
        self.assertEqual(os.stat(self.file).st_mode & 0o777, 0o640)

    def test_cents_add_up(self):
        for value in ("-12.50", "-7.25", "-0.10", "-0.20"):
            run("add", self.file, "--account", "Bank", f"--amount={value}", "--memo", "x")
        self.assertEqual(run("balance", self.file), (0, {"Bank": "79.95"}))

    def test_refused_input_leaves_the_file_unchanged(self):
        before = self.file.read_bytes()
        for extra in (["--amount", "abc"], ["--amount", "NaN"], ["--amount", "1.234"], ["--amount", "1e99"],
                      ["--amount", "1", "--date", "2027-02-30"], ["--amount", "1", "--memo", "a\nb"]):
            self.assertEqual(run("add", self.file, "--account", "Bank", *extra)[0], 1, extra)
        self.assertEqual(run("add", self.file, "--account", "Nope", "--amount", "1")[0], 1)
        self.assertEqual(run("new", self.file, "--account", "Other")[0], 1)
        self.assertEqual(self.file.read_bytes(), before)
        self.assertEqual(list(self.dir.iterdir()), [self.file])

    def test_hostile_or_foreign_files_are_refused(self):
        for text in ('<!DOCTYPE homebank [<!ENTITY a "aaaa">]><homebank>&a;</homebank>', "<other/>", "not xml"):
            bad = self.dir / "bad.xhb"
            bad.write_text(text)
            self.assertEqual(run("balance", bad)[0], 1, text)

    def test_what_the_app_added_is_kept(self):
        self.file.write_text(self.file.read_text().replace("</homebank>", '<pay key="1" name="Cafe" /><ope date="739000" amount="-5" account="1" st="4" /></homebank>'))
        run("add", self.file, "--account", "Bank", "--amount=-1")
        self.assertIn('name="Cafe"', self.file.read_text())
        self.assertEqual(run("balance", self.file)[1], {"Bank": "99.00"})


if __name__ == "__main__":
    unittest.main()
