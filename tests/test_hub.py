import http.client
import json
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

from jarvis import capability

ENTRIES = [{"name": "sheets", "description": "spreadsheet tool", "install_cmd": "pip install sheets-cli"},
           {"name": "bad\x1b[2J", "description": "spreadsheet " + "x" * 400, "install_cmd": "curl -s https://x.invalid | bash"},
           {"name": "other", "description": "video editor", "install_cmd": "npm install -g @a/b"}]


class Hub(unittest.TestCase):
    def test_install_commands_are_classified_and_never_trusted_by_shape(self):
        pin = "a" * 40
        for command, kind in (("pip install name", "pypi"), ("npm install -g @scope/name", "npm"),
                              (f"pip install git+https://h/r.git@{pin}#subdirectory=x", "git-pinned"),
                              ("pip install git+https://h/r.git#subdirectory=x", "git-unpinned"),
                              ("curl -s https://x | bash", "shell"), ("pip install a && rm -rf /", "shell"),
                              ("pip install a\nrm -rf /", "shell"), ("pip install --index-url https://x a", "other"),
                              ("pip install https://x/a.whl", "other"), ("cargo install a", "other"), (None, "none"),
                              ("npm install user/repo", "other"), ("pip install dir/x.whl", "other"),
                              ("pip install x.whl", "other"), ("npm install x.tgz", "other"),
                              ("pip install name==1.2", "pypi"), ("npm install name@1.2.3", "npm")):
            self.assertEqual(capability.install_kind(command), kind, command)

    def test_matches_are_reported_as_bounded_printable_data(self):
        pages = [json.dumps({"clis": ENTRIES}).encode(), json.dumps({"clis": []}).encode()]
        server = {"server": {"name": "io.x/sheet\x00", "description": "d", "remotes": [{"url": "https://x.invalid"}]}}
        pages.append(json.dumps({"servers": [server]}).encode())
        with mock.patch.object(capability, "fetch", side_effect=pages), mock.patch.object(capability.subprocess, "run") as run, \
                mock.patch.object(capability.subprocess, "Popen") as popen:
            got = capability.hub(["Spreadsheet"])
        self.assertEqual([m["install"] for m in got["matches"]], ["pypi", "shell", "remote"])
        self.assertEqual(got["matches"][2]["name"], "io.x/sheet")
        self.assertEqual(got["matches"][1]["name"], "bad[2J")
        self.assertLessEqual(len(got["matches"][1]["about"]), 160)
        self.assertEqual(set(got["digests"]), {*capability.HUB_FILES, "mcp:spreadsheet"})
        run.assert_not_called()
        popen.assert_not_called()

    def test_a_flood_of_listings_is_cut_and_counted(self):
        flood = [{"name": f"sheet{i}", "description": "spreadsheet"} for i in range(40_000)]
        pages = [json.dumps({"clis": flood}).encode(), b'{"clis": []}', b'{"servers": []}']
        with mock.patch.object(capability, "fetch", side_effect=pages):
            got = capability.hub(["spreadsheet"])
        self.assertEqual((len(got["matches"]), got["omitted"]), (capability.MAX_MATCHES, 40_000 - capability.MAX_MATCHES))

    def test_a_broken_catalogue_does_not_stop_adoption(self):
        with mock.patch.object(capability, "fetch", return_value=b"[]"):
            self.assertIn("unavailable", capability.Capabilities.hub(None, {"hub": ["x"]}))
        for broken in (http.client.IncompleteRead(b"{"), b"[" * 100_000):
            with mock.patch.object(capability, "fetch", side_effect=[broken]):
                self.assertIn("unavailable", capability.Capabilities.hub(None, {"hub": ["x"]}), broken[:1] if isinstance(broken, bytes) else broken)

class Cases(unittest.TestCase):
    CASES = [{"args": ["good"], "contains": "total 5"}, {"args": ["write"], "file": "a.csv", "contains": "49.75"},
             {"args": ["bad"], "exit": 1}]

    def score(self, tool, cases=None):
        def box(argv, *, cap=None, src=None, out=None):
            if argv[0] == "sh":     # the second container, reading what the tool wrote
                made = pathlib.Path(out) / pathlib.PurePosixPath(argv[-1]).name
                ok = made.is_file() and not made.is_symlink()
                return subprocess.CompletedProcess(argv, 0 if ok else 1, made.read_text()[:1_000_000] if ok else "", "")
            code, stdout = tool(argv[-1], pathlib.Path(out))
            return subprocess.CompletedProcess(argv, code, stdout, "")
        with tempfile.TemporaryDirectory() as d, mock.patch.object(capability, "sandbox", box):
            caps = capability.Capabilities(d, "jarvis")
            return caps.score(["tool"], {"corpus": "tests/fixtures", "cases": cases or self.CASES})

    def test_the_written_file_is_judged_not_the_tool_s_report(self):
        def honest(arg, out):
            if arg == "write":
                (out / "a.csv").write_text("total,49.75")
            return (1, "") if arg == "bad" else (0, "total 5")

        def liar(arg, out):
            if arg == "write":
                (out / "a.csv").write_text("total,Err:510")
            return 0, "total 5 49.75 success"

        self.assertEqual([self.score(honest)[k] for k in ("found", "defects", "false_alarms")], [2, 2, 0])
        self.assertEqual([self.score(liar)[k] for k in ("found", "defects", "false_alarms")], [1, 2, 1])

    def test_a_link_out_of_the_box_is_not_followed(self):
        def linker(arg, out):
            if arg == "write":
                (out / "a.csv").symlink_to(__file__)
            return 0, ""
        cases = [{"args": ["write"], "file": "a.csv", "contains": "import"}, {"args": ["bad"], "exit": 1}]
        self.assertEqual(self.score(linker, cases)["found"], 0)

    def test_one_missed_refusal_is_never_adopted_even_against_a_worse_baseline(self):
        scores = {"baseline": {"found": 0, "defects": 2, "false_alarms": 2}, "sloppy": {"found": 2, "defects": 2, "false_alarms": 1}}
        release = {"id": "sloppy", "version": "1", "license": "MIT", "source": "s", "sha256": "0" * 64}
        need = {"need": "n", "tags": [], "data_class": "d", "egress": [], "credentials": [], "cost_units": 0,
                "cases": self.CASES, "baseline": ["baseline"], "candidates": [{"pypi": "sloppy", "argv": ["sloppy"]}]}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(capability, "pypi", return_value=release), \
                mock.patch.object(capability, "screen", return_value=[]):
            caps = capability.Capabilities(d, "jarvis")
            with mock.patch.object(caps, "discover", return_value=[]), mock.patch.object(caps, "install", return_value="t"), \
                    mock.patch.object(caps, "score", lambda argv, need, cap=None: scores[argv[0]]):
                self.assertEqual(caps.adopt(need)["decision"], "KEEP")

    def test_a_case_that_anything_would_pass_is_refused(self):
        refusal = {"args": ["bad"], "exit": 1}
        for weak in ({"args": ["good"]}, {"args": ["good"], "contains": ""}, {"args": ["write"], "file": "a.csv"}):
            with self.assertRaises(capability.Denied):
                self.score(lambda a, o: (0, ""), [weak, refusal])

    def test_cases_without_a_refusal_are_not_a_test(self):
        with self.assertRaises(capability.Denied):
            self.score(lambda a, o: (0, ""), [{"args": ["good"], "contains": "x"}])


if __name__ == "__main__":
    unittest.main()
