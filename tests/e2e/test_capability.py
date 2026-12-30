"""Real capability lifecycle: locked bytes from the index, real sandbox, real consumer."""
import json, pathlib, sys, tempfile, unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from jarvis import capability as cap

NEED = cap.load_need("python-lint")
LOCKED = json.loads(cap.LOCK.read_text(encoding="utf-8"))[0]
CORPUS = ROOT / NEED["corpus"]


class Lifecycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.caps = cap.Capabilities(cls.tmp.name, "jarvis")
        cls.caps.restore(LOCKED, NEED)

    def test_1_consumer_uses_it_on_this_repository(self):
        r = self.caps.run("ruff", ROOT, ["jarvis", "scripts", "tests/e2e", "tests/native", "tests/isolation",
                                         *(p.relative_to(ROOT).as_posix() for p in (ROOT / "tests").glob("*.py"))])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.caps.run("ruff", CORPUS, ["defects"]).returncode, 1)
        self.assertEqual(self.caps.adopt(NEED)["decision"], "KEEP")

    def test_2_other_projects_have_no_access(self):
        other = cap.Capabilities(self.tmp.name, "sandbox")
        with self.assertRaisesRegex(cap.Denied, "not active"):
            other.run("ruff", CORPUS)
        with self.assertRaisesRegex(cap.Denied, "another project"):
            other.restore(LOCKED, NEED)
        self.assertEqual(other.search("python-lint"), [])

    def test_3_altered_artifacts_are_refused(self):
        d = self.caps._dir(LOCKED)
        victim = next(p for p in (d / "tree").rglob("*") if p.is_file() and p.suffix == ".py")
        for path in (victim, d / LOCKED["wheel"]):
            original = path.read_bytes()
            try:
                path.chmod(0o666)
            except PermissionError:     # native Linux: files belong to the sandbox uid
                extra = d / "tree/planted.py"
                extra.write_text("x = 1\n")
                with self.assertRaisesRegex(cap.Denied, "differs"):
                    self.caps.run("ruff", CORPUS)
                extra.unlink()
                continue
            path.write_bytes(original + b"\n")
            with self.assertRaisesRegex(cap.Denied, "differs"):
                self.caps.run("ruff", CORPUS)
            path.write_bytes(original)
        self.caps.run("ruff", CORPUS, ["clean"])
        with self.assertRaisesRegex(cap.Denied, "digest"):
            cap.Capabilities(self.tmp.name, "p3").install({**LOCKED, "sha256": "0" * 64})

    def test_4_candidate_code_has_no_network_secrets_or_write_access(self):
        code = ("import os,socket\nfor f in (lambda: socket.create_connection(('1.1.1.1',443),2), lambda: open('/src/x','w'),"
                " lambda: open('/cap/x','w')):\n  try: f(); print('allowed')\n  except OSError: print('denied')\n"
                "print([k for k in os.environ if 'TOKEN' in k or 'KEY' in k], os.getuid())")
        with mock.patch.dict("os.environ", {"GH_TOKEN": "x"}):
            r = cap.sandbox(["python", "-c", code], cap=self.caps._dir(LOCKED) / "tree", src=CORPUS)
        self.assertEqual(r.stdout.split("\n")[:4], ["denied", "denied", "denied", "[] 12001"])

    def test_5_disable_then_revoke(self):
        self.caps.retire("ruff", "disabled", "test")
        with self.assertRaisesRegex(cap.Denied, "not active"):
            self.caps.run("ruff", CORPUS)
        scope, version = self.caps.scope, LOCKED["version"]
        for step in ("screened", "tested", "active"):
            self.caps.registry.transition(scope, "ruff", version, step, "re-enabled")
        self.caps.run("ruff", CORPUS, ["clean"])
        self.caps.retire("ruff", "revoked", "advisory")
        with self.assertRaises(ValueError):
            self.caps.registry.transition(scope, "ruff", version, "screened", "revival")
        self.assertEqual(self.caps.export(), [])

    def test_screening_refuses_with_reasons(self):
        good = {"wheel": "x-any.whl", "license": "MIT", "yanked": False, "requires": [], "size": 1,
                "published": "2026-01-01T00:00:00Z", "url": "https://files.pythonhosted.org/x"}
        self.assertEqual(cap.screen(good, NEED), [])
        for bad in ({"license": "GPL-3.0"}, {"yanked": True}, {"requires": ["y"]}, {"size": 10**9}, {"wheel": None},
                    {"published": "2999-01-01T00:00:00Z"}, {"url": "https://evil.invalid/x"}):
            self.assertEqual(len(cap.screen({**good, **bad}, NEED)), 1, bad)


if __name__ == "__main__":
    unittest.main()
