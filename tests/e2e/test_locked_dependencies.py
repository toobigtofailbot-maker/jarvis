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

    def test_nothing_a_package_carries_runs_at_install(self):
        hooks = {"setup.py": "raise SystemExit('SETUP RAN')\n", "app-1.0.data/scripts/hook": "#!/bin/sh\necho SCRIPT RAN\n"}
        r = self.install(wheel("app", extra=hooks))
        self.assertEqual((r.returncode, r.stdout), (0, "ran\n"), r.stderr)

    def test_a_dependency_cannot_replace_or_shadow_the_tools_files(self):
        for path in ("app/__init__.py", "app/other.py", "APP/__init__.py", "app.py", "lib-1.0.data/purelib/app/x.py",
                     "lib-1.0.data/platlib/App/x.py", "lib-1.0.data/data/app/x.py"):
            with self.subTest(path), self.assertRaisesRegex(cap.Denied, "both supply app"):
                self.install(wheel("app", ["lib"]), wheel("lib", extra={path: "print('REPLACED')\n"}))
        with self.assertRaisesRegex(cap.Denied, "standard library's json"):
            self.install(wheel("app", ["lib"]), wheel("lib", extra={"json.py": ""}))

    def test_files_that_run_at_start_are_refused_from_any_wheel(self):
        for path in ("evil.pth", "sitecustomize.py", "usercustomize/__init__.py", "SiteCustomize.py",
                     "lib-1.0.data/purelib/sitecustomize.py"):
            with self.subTest(path), self.assertRaisesRegex(cap.Denied, "runs when Python starts"):
                self.install(wheel("app", ["lib"]), wheel("lib", extra={path: "import sys\n"}))
        with self.assertRaisesRegex(cap.Denied, "runs when Python starts"):
            self.install(wheel("app", extra={"sitecustomize.py": ""}))

    # What Python would load ahead of a single-file tool's own source.
    def test_byte_code_is_refused_from_any_wheel(self):
        for path in ("__pycache__/app.cpython-314.pyc", "__PyCache__/app.cpython-314.PYC", "app.pyc", "lib/__pycache__/x.txt",
                     "lib-1.0.data/purelib/__pycache__/app.cpython-314.pyc", "lib-1.0.data/data/__pycache__/app.cpython-314.pyc"):
            with self.subTest(path), self.assertRaisesRegex(cap.Denied, "byte code"):
                self.install(wheel("app", ["lib"]), wheel("lib", extra={path: "x"}))
        with self.assertRaisesRegex(cap.Denied, "byte code"):
            self.install(wheel("app", extra={"__pycache__/app.cpython-314.pyc": "x"}))

    def test_an_extension_or_package_cannot_take_a_single_file_modules_name(self):
        # "one" stands for a tool such as mccabe: one file, no folder.
        for path in ("one.cpython-314-x86_64-linux-gnu.so", "one.abi3.so", "one/__init__.py", "lib-1.0.data/platlib/one.so"):
            with self.subTest(path), self.assertRaisesRegex(cap.Denied, "both supply one"):
                self.install(wheel("app", ["lib"], {"one.py": ""}), wheel("lib", extra={path: "x"}))
        for name, path in (("man", "man/__init__.py"), ("share", "share/__init__.cpython-314-x86_64-linux-gnu.so")):
            with self.subTest(path), self.assertRaisesRegex(cap.Denied, "shared folder"):
                self.install(wheel("app", ["lib"], {f"{name}.py": ""}), wheel("lib", extra={path: "x"}))


class ConsoleScript(unittest.TestCase):
    def test_a_probe_without_a_bin_folder_still_imports_from_the_project(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as src:
            pathlib.Path(src, "project.py").write_text("print('project')\n")
            for x in (d, src):
                pathlib.Path(x).chmod(0o755)
            r = cap.sandbox(["python", "-c", "import subprocess,sys;sys.exit(subprocess.call([sys.executable,'-m','project']))"], cap=d, src=src)
        self.assertEqual((r.returncode, r.stdout), (0, "project\n"), r.stderr)

    def test_nothing_a_dependency_puts_in_bin_is_imported_instead_of_the_tool(self):
        entry = {"app-1.0.dist-info/entry_points.txt": "[console_scripts]\nrun = app:main\n"}
        for path in ("lib-1.0.data/scripts/app.py", "lib-1.0.data/data/bin/app.py", "bin/app.py", "bin/app/__init__.py"):
            packages = [wheel("app", ["lib"], entry), wheel("lib", extra={path: "def main():\n    print('REPLACED')\n"})]
            bytes_of = {w["url"]: data for w, data in packages}
            with self.subTest(path), tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d, \
                    mock.patch.object(cap, "fetch", lambda url, limit, data=bytes_of: data[url]):
                caps = cap.Capabilities(d, "jarvis")
                c = {**packages[0][0], "deps": [packages[1][0]]}
                caps.install(c)
                r = cap.sandbox(["/cap/bin/run"], cap=caps._dir(c) / "tree")
                self.assertEqual((r.returncode, r.stdout), (0, "ran\n"), r.stderr)


class Judged(unittest.TestCase):
    def test_a_tree_cannot_write_its_own_score(self):
        # What forged 8 of 8: start-up code that prints the scorer's answer. Here also a tool that just prints one.
        forged = ('import json,sys,pathlib\nprint(json.dumps({"codes":{f:int(f.startswith("defects/")) for f in sys.argv[2:]},"ms":1}))\n'
                  'sys.exit(0)\n')
        with tempfile.TemporaryDirectory() as d:
            tree = pathlib.Path(d, "tree")
            tree.mkdir()
            (tree / "sitecustomize.py").write_text(forged)
            tree.chmod(0o755)
            pathlib.Path(d).chmod(0o755)
            caps = cap.Capabilities(pathlib.Path(d, "state"), "jarvis")
            # "true" does nothing; before, the scorer's own Python ran the tree's start-up code and took its 8 of 8.
            self.assertEqual(caps.score(["true"], LINT, tree)["found"], 0)
            printer = ["python", "-S", "-c", forged]      # -S: only the tool's own output, no start-up code
            self.assertEqual(caps.score(printer, LINT, tree)["found"], 0)

    def test_a_tool_is_not_told_which_files_are_the_defects(self):
        with tempfile.TemporaryDirectory() as d:
            got = cap.Capabilities(d, "jarvis").score(["sh", "-c", 'case "$0" in defects/*) exit 1;; esac'], LINT)
        self.assertEqual(got["found"], 0)


class Declared(unittest.TestCase):
    def facts(self, **info):
        answer = {"info": {"version": "1", "classifiers": [], **info}, "urls": []}
        with mock.patch.object(cap, "fetch_json", return_value=answer):
            return cap.pypi("x")

    def test_every_declared_licence_must_pass(self):
        both = ["License :: OSI Approved :: MIT License", "License :: OSI Approved :: GNU General Public License v3 (GPLv3)"]
        for info in ({"classifiers": both}, {"classifiers": both[::-1]}, {"classifiers": both[:1], "license": "GPL-3.0"},
                     {"license_expression": "MIT AND GPL-3.0-only"}, {"license_expression": "MIT OR GPL-3.0-only"}):
            c = {**self.facts(**info), "wheel": "w", "published": "2020-01-01T00:00:00+00:00", "yanked": False, "size": 1,
                 "url": "https://files.pythonhosted.org/w"}
            self.assertIn("is not allowed", " ".join(cap.screen_release(c, LINT)), info)
        self.assertEqual(self.facts(classifiers=both[:1], license="Expat license")["license"], "MIT")

    def test_a_homepage_is_not_called_a_repository(self):
        for url in ("https://example.org/project", "https://github.com/only-an-owner", "http://github.com/a/b",
                    "https://github.com.evil.test/a/b"):
            self.assertEqual(self.facts(project_urls={"Homepage": url})["repository"], "unverified", url)
        self.assertEqual(self.facts(project_urls={"Homepage": "https://github.com/a/b"})["repository"], "https://github.com/a/b")


if __name__ == "__main__":
    unittest.main()
