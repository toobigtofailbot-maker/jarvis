"""A tool with dependencies through the whole path: real index, real sandbox. Bad locks with wheels built here."""
import hashlib, io, pathlib, sys, tempfile, unittest, zipfile
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from jarvis import capability as cap

LINT = cap.load_need("python-lint")


def locked(name, version, sha256):
    return {"pypi": name, "version": version, "sha256": sha256}


# flake8 and the three packages it needs, as released. All MIT.
FLAKE8 = {**locked("flake8", "7.5.0", "637ea1a443a78ed6ee461725cdf71ca93bc5cde0abf25436dbebdc3880b4e078"),
          "argv": ["python", "-m", "flake8", "--isolated", "--select", "F,E9"],
          "deps": [locked("pycodestyle", "2.15.0", "12fd2f73c7b8ee8845a0431111df8faf4c1a07d6e64e2ee7f0c74014dab14181"),
                   locked("pyflakes", "4.1.0", "b2e05e6bac8e49b67be2a6ffa63422c60f7193fc72e8180255907b41ec997dc1"),
                   locked("mccabe", "0.7.0", "6c2d30ab6be0e4a46919781807b4f0d834ebdd6c6e3dca0bda5a15f863427b6e")]}


def need(*candidates):
    return {**LINT, "need": "python-lint-locked", "candidates": list(candidates)}


class RealTool(unittest.TestCase):
    def test_adopt_use_restore_and_roll_back(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as e:
            caps = cap.Capabilities(d, "jarvis")
            report = caps.adopt(need(FLAKE8))
            self.assertEqual(report["decision"], "ADOPT", report["candidates"])
            self.assertEqual(caps.run("flake8", ROOT / LINT["corpus"], ["defects"]).returncode, 1)
            lock = caps.export()[0]
            self.assertEqual(sorted(x["id"] for x in lock["deps"]), ["mccabe", "pycodestyle", "pyflakes"])

            other = cap.Capabilities(e, "jarvis")
            bad = {**lock, "deps": [{**lock["deps"][0], "sha256": "0" * 64}, *lock["deps"][1:]]}
            with self.assertRaisesRegex(cap.Denied, "differs from the lock"):
                other.restore(bad, need(FLAKE8))
            self.assertEqual(other.restore(lock, need(FLAKE8)), "active")

            caps.retire("flake8", "revoked", "test of rollback")
            with self.assertRaisesRegex(cap.Denied, "not active"):
                caps.run("flake8", ROOT / LINT["corpus"])

    def test_source_only_dependencies_stay_blocked_and_the_reason_is_kept(self):
        # odfpy ships no wheel: installing it would run its build script.
        spec = {**FLAKE8, "deps": [*FLAKE8["deps"], locked("odfpy", "1.4.1", "db766a6e59c5103212f3cc92ec8dd50a0f3a02790233ed0b52148b70d3c438ec")]}
        with tempfile.TemporaryDirectory() as d:
            caps = cap.Capabilities(d, "jarvis")
            report = caps.adopt(need(spec))
            self.assertEqual(report["decision"], "KEEP")
            self.assertIn("odfpy: no wheel", report["candidates"][0]["result"])
            self.assertEqual(caps.status("flake8", "7.5.0"), "revoked")


def wheel(name, requires=(), extra=None):
    files = {f"{name}/__init__.py": "def main():\n    print('ran')\n",
             f"{name}-1.0.dist-info/METADATA": f"Metadata-Version: 2.1\nName: {name}\nVersion: 1.0\n" + "".join(f"Requires-Dist: {r}\n" for r in requires),
             f"{name}-1.0.dist-info/WHEEL": "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n", **(extra or {})}
    files[f"{name}-1.0.dist-info/RECORD"] = "".join(f"{f},,\n" for f in [*files, f"{name}-1.0.dist-info/RECORD"])
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for f, body in files.items():
            z.writestr(f, body)
    data = data.getvalue()
    return {"id": name, "version": "1.0", "wheel": f"{name}-1.0-py3-none-any.whl", "url": name, "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}, data


class BadLocks(unittest.TestCase):
    def install(self, root, *deps, tamper=False):
        bytes_of = {w["url"]: data for w, data in (root, *deps)}
        if tamper:
            bytes_of[deps[0][0]["url"]] += b"x"
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d, mock.patch.object(cap, "fetch", lambda url, limit: bytes_of[url]):
            caps = cap.Capabilities(d, "jarvis")
            c = {**root[0], "deps": [w for w, _ in deps]}
            caps.install(c)
            return cap.sandbox(["python", "-c", "import app; app.main()"], cap=caps._dir(c) / "tree")

    def test_an_exact_set_installs(self):
        self.assertEqual(self.install(wheel("app", ["lib"]), wheel("lib")).stdout, "ran\n")

    def test_a_missing_extra_or_altered_package_is_refused(self):
        with self.assertRaisesRegex(cap.Denied, "lib"):
            self.install(wheel("app", ["lib"]))
        with self.assertRaisesRegex(cap.Denied, "extra .*spare"):
            self.install(wheel("app"), wheel("spare"))
        with self.assertRaisesRegex(cap.Denied, "digest of lib"):
            self.install(wheel("app", ["lib"]), wheel("lib"), tamper=True)
        with self.assertRaisesRegex(cap.Denied, "lib"):
            self.install(wheel("app", ["lib>=2"]), wheel("lib"))

    def test_a_dependency_named_without_version_and_hash_is_refused(self):
        with self.assertRaisesRegex(cap.Denied, "not locked"):
            cap.dependency({"pypi": "anything"})

    def test_nothing_a_package_carries_runs_at_install_or_start(self):
        # A .pth line runs at interpreter start in a site directory. The install target and /cap are not one.
        hooks = {"evil.pth": "import sys; print('PTH RAN'); sys.exit(9)\n", "setup.py": "raise SystemExit('SETUP RAN')\n",
                 "app-1.0.data/scripts/hook": "#!/bin/sh\necho SCRIPT RAN\n"}
        r = self.install(wheel("app", extra=hooks))
        self.assertEqual((r.returncode, r.stdout), (0, "ran\n"), r.stderr)


if __name__ == "__main__":
    unittest.main()
