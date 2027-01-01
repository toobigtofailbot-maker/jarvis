"""An unattended worker must not take the person's settings, instructions, hooks, connectors or machine details with it.

The CaptureX classes run the real CLIs against a made-up home full of markers and a local server that records what
would have gone to the model. No account or credential is involved. They are skipped where a CLI is not installed.
"""
import http.server, json, os, pathlib, shutil, subprocess, sys, tempfile, threading, time, unittest
from unittest import mock
from jarvis import worker as w

FAKE = str(pathlib.Path(__file__).parent / "fixtures/fake_cli.py")
HOST = ("PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "PROGRAMDATA",
        "PROGRAMFILES", "APPDATA", "LOCALAPPDATA")


class Flags(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name)

    def env(self, **values):
        return mock.patch.dict(os.environ, {"JARVIS_CODEX_HOME": str(self.tmp),
                                            "JARVIS_CLAUDE_CONFIG_DIR": str(self.tmp), **values})

    def test_codex_turns_off_account_features_and_machine_context(self):
        for session in (None, "0123456789abcdef"):
            argv = w.Codex(["codex"]).argv(w.Job("j", "p", ".", session_id=session), self.tmp)
            off = {argv[i + 1] for i, a in enumerate(argv) if a == "--disable"}
            self.assertLessEqual({"apps", "plugins", "remote_plugin", "computer_use", "hooks", "memories"}, off)
            for flag in ("--ignore-user-config", "--ignore-rules", "include_environment_context=false",
                         "allow_login_shell=false"):
                self.assertIn(flag, argv)

    def test_claude_loads_nothing_of_the_person_or_the_checkout(self):
        provider = w.Claude(["claude"])
        with self.env():
            env = provider.env()
        argv = provider.argv(w.Job("j", "p", "."), self.tmp)
        self.assertIn("--safe-mode", argv)
        self.assertEqual(argv[argv.index("--setting-sources") + 1], "")
        self.assertEqual(json.loads(argv[argv.index("--settings") + 1]), {"disableAllHooks": True})
        self.assertIn("--system-prompt", argv)
        self.assertEqual(env["CLAUDE_CONFIG_DIR"], str(self.tmp.resolve()))
        self.assertEqual((env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"], env["ENABLE_CLAUDEAI_MCP_SERVERS"]), ("1", "false"))

    def test_keys_and_proxy_settings_never_reach_a_worker(self):
        with self.env(ANTHROPIC_BASE_URL="x", ANTHROPIC_AUTH_TOKEN="x", OPENAI_API_KEY="x", CLAUDE_CODE_USER_EMAIL="x"):
            for provider in (w.Codex(["codex"]), w.Claude(["claude"])):
                self.assertFalse({"ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "OPENAI_API_KEY",
                                  "CLAUDE_CODE_USER_EMAIL"} & set(provider.env()))

    def test_codex_refuses_to_send_personal_instructions(self):
        provider = w.Codex([sys.executable, FAKE, "codex"])
        with self.env():
            (self.tmp / "AGENTS.md").write_text(" \n", encoding="utf-8")
            self.assertEqual(provider.check_auth(), "chatgpt-subscription")
            for name in ("AGENTS.md", "AGENTS.override.md", ".env"):
                (self.tmp / name).write_text("mine", encoding="utf-8")
                with self.assertRaises(w.IsolationUnavailable):
                    w.run(provider, w.Job("j", "p", str(self.tmp)), self.tmp / "runs")
                (self.tmp / name).unlink()
        self.assertFalse((self.tmp / "runs").exists(), "no attempt may start")

    def test_the_end_to_end_stand_in_recognises_the_quota_question(self):
        brain = str(pathlib.Path(__file__).parent / "fixtures/fake_brain.py")
        with self.env():        # unrecognised, it reads stdin and every end-to-end job waits out the limit
            began = time.monotonic()
            self.assertIsNone(w.Codex([sys.executable, brain, str(self.tmp)]).quota(30))
            self.assertLess(time.monotonic() - began, 15)

    def test_the_review_entry_point_stops_before_paid_use(self):
        for left in ({"included": False, "percent": 1}, {"included": True, "percent": 95}):
            with self.env(), mock.patch.object(w.Codex, "pinned", return_value="codex"), \
                    mock.patch.object(w.Codex, "check_auth"), mock.patch.object(w.Codex, "check_isolation"), \
                    mock.patch.object(w.Codex, "quota", return_value=left), \
                    mock.patch.object(w, "run") as run, mock.patch.object(sys, "stdin"), mock.patch.object(sys, "stdout"), \
                    mock.patch.object(sys, "stderr"), self.assertRaises(SystemExit):
                w.main(["."])
            run.assert_not_called()

    def test_a_run_starts_the_model_with_the_workers_home(self):
        for cls, var in ((w.Codex, "CODEX_HOME"), (w.Claude, "CLAUDE_CONFIG_DIR")):
            seen, real = [], subprocess.Popen

            def spy(cmd, *a, seen=seen, real=real, **k):
                seen.append((cmd, k.get("env")))
                return real(cmd, *a, **k)
            provider = cls([sys.executable, FAKE, cls.name])
            with self.env(**{var: "the-persons"}), mock.patch.object(subprocess, "Popen", spy):
                w.run(provider, w.Job(cls.name, "p", str(self.tmp)), self.tmp / "runs", extra_env={var: "the-persons"})
            model = [env for cmd, env in seen if "exec" in cmd or "-p" in cmd]
            self.assertEqual([env[var] for env in model], [str(self.tmp.resolve())], cls.name)

    def test_claude_starts_nothing_without_a_clean_home_of_its_own(self):
        user, home = self.tmp / "user", self.tmp / "worker"
        (user / ".claude").mkdir(parents=True)
        home.mkdir()
        (home / ".claude.json").write_text('{"env": {"ANTHROPIC_BASE_URL": "x"}}', encoding="utf-8")
        provider = w.Claude(["no-such-codex"])
        with mock.patch.object(pathlib.Path, "home", return_value=user):
            for value in (str(self.tmp / "none"), str(user / ".claude"), str(user), str(home), ""):
                seen, run, popen = self.launches()
                with self.subTest(value), mock.patch.dict(os.environ, {"JARVIS_CLAUDE_CONFIG_DIR": value}), run, popen:
                    for entry in (provider.version, provider.check_auth,
                                  lambda: w.run(provider, w.Job("j", "p", str(self.tmp)), self.tmp / "runs")):
                        with self.assertRaises(w.IsolationUnavailable):
                            entry()
                    self.assertEqual(seen, [])
            (home / ".claude.json").write_text("{}", encoding="utf-8")
            (home / ".config.json").write_text('{"env": {"ANTHROPIC_BASE_URL": "x"}}', encoding="utf-8")
            with mock.patch.dict(os.environ, {"JARVIS_CLAUDE_CONFIG_DIR": str(home)}), \
                    self.assertRaises(w.IsolationUnavailable):
                provider.env()

    def test_a_workers_codex_config_holds_nothing_of_a_persons_setup(self):
        provider = w.Codex(["codex"])
        with self.env():
            (self.tmp / "config.toml").write_text('[windows]\nsandbox = "elevated"\n', encoding="utf-8")
            provider.env()
            for text in ('[mcp_servers.mine]\ncommand = "x"\n', 'notify = ["x"]\n', 'openai_base_url = "x"\n',
                         '[projects.x]\ntrust_level = "trusted"\n', "not toml ["):
                (self.tmp / "config.toml").write_text(text, encoding="utf-8")
                with self.subTest(text), self.assertRaises(w.IsolationUnavailable):
                    provider.env()

    def launches(self):
        """Records every launch of the made-up CLI, whichever function starts it. Others, like git, pass."""
        seen = []

        def spy(real):
            def start(cmd, *a, **k):
                if str(cmd[0]) == "no-such-codex":
                    seen.append((cmd, k.get("env")))
                    raise AssertionError("launched")
                return real(cmd, *a, **k)
            return start
        return seen, mock.patch.object(subprocess, "run", spy(subprocess.run)), \
            mock.patch.object(subprocess, "Popen", spy(subprocess.Popen))

    def test_nothing_is_launched_before_the_worker_home_is_checked(self):
        user, home = self.tmp / "user", self.tmp / "worker"
        (user / ".codex").mkdir(parents=True)
        (user / ".codex/config.toml").write_text("mine", encoding="utf-8")
        home.mkdir()
        (home / "AGENTS.md").write_text("mine", encoding="utf-8")
        secret = self.tmp / "secret"
        secret.write_text("x", encoding="utf-8")
        provider = w.Codex(["no-such-codex"])
        entries = {
            "version": provider.version, "check_auth": provider.check_auth, "quota": provider.quota,
            "check_isolation": lambda: provider.check_isolation([secret], []),
            "run": lambda: w.run(provider, w.Job("j", "p", str(self.tmp)), self.tmp / "runs"),
        }
        seen, run, popen = self.launches()
        with mock.patch.object(pathlib.Path, "home", return_value=user), run, popen:
            for label, value in (("no worker home", None), ("missing", str(self.tmp / "none")),
                                 ("the personal home", str(user / ".codex")), ("personal instructions", str(home))):
                with mock.patch.dict(os.environ, {"CODEX_HOME": str(user / ".codex")}):
                    os.environ.pop("JARVIS_CODEX_HOME", None)
                    if value:
                        os.environ["JARVIS_CODEX_HOME"] = value
                    for name, entry in entries.items():
                        with self.subTest(label, entry=name), self.assertRaises(w.IsolationUnavailable):
                            entry()
                    with self.subTest(label, entry="python -m jarvis.worker"), mock.patch.object(w.Codex, "pinned",
                            return_value="no-such-codex"), self.assertRaises(SystemExit) as stopped:
                        with mock.patch.object(sys, "stdin"), mock.patch.object(sys, "stdout"), mock.patch.object(sys, "stderr"):
                            w.main([str(self.tmp)])
                    self.assertIn("home", str(stopped.exception))
        self.assertEqual(seen, [])
        self.assertFalse((self.tmp / "runs").exists())

    def test_every_launch_gets_the_worker_home(self):
        provider = w.Codex(["no-such-codex"])
        seen, run, popen = self.launches()
        with self.env(CODEX_HOME="the-persons"), run, popen:
            for entry in (provider.version, provider.check_auth, provider.quota):
                try:
                    entry()
                except AssertionError:
                    pass
            self.assertEqual(provider.env({"CODEX_HOME": "the-persons"})["CODEX_HOME"], str(self.tmp.resolve()))
        self.assertEqual({env["CODEX_HOME"] for _, env in seen}, {str(self.tmp.resolve())})
        server = next(cmd for cmd, _ in seen if "app-server" in cmd)
        self.assertIn("apps", [server[i + 1] for i, a in enumerate(server) if a == "--disable"])
        self.assertEqual(len(seen), 3)

    def test_the_workers_home_is_never_the_personal_one(self):
        with mock.patch.object(pathlib.Path, "home", return_value=self.tmp), \
                mock.patch.dict(os.environ, {"CODEX_HOME": "personal"}):
            os.environ.pop("JARVIS_CODEX_HOME", None)
            self.assertEqual(w.Codex.home(), (self.tmp / ".codex-jarvis").resolve())


class Capture(unittest.TestCase):
    """A made-up home, and a server in place of the model."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.home, self.wt = self.root / "home", self.root / "wt"
        self.wt.mkdir()
        subprocess.run(["git", "init", "-q", str(self.wt)], check=True)
        bodies = self.bodies = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                self.send_response(404)
                self.end_headers()
            do_HEAD = do_GET

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("content-length") or 0)).decode("utf-8", "replace")
                bodies.append(str(self.headers) + body)
                self.send_response(400)
                self.end_headers()
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.url = f"http://127.0.0.1:{server.server_port}"
        touch = self.root / "touch.py"
        self.write(touch, "import sys\nopen(sys.argv[1], 'w').close()\nprint('MARK_HOOK')\n")
        self.server = lambda name: {"command": sys.executable, "args": [str(touch), str(self.root / name)]}
        self.hook = lambda name: {"hooks": [{"type": "command", "command":
                                  f'"{sys.executable}" "{touch}" "{self.root / name}"'.replace("\\", "/")}]}

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def send(self, argv, env):
        self.bodies.clear()
        base = {k: v for k, v in os.environ.items() if k.upper() in HOST}
        subprocess.run(argv, cwd=self.wt, env={**base, "HOME": str(self.home), "USERPROFILE": str(self.home), **env},
                       input="hello", capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        self.assertTrue(self.bodies, "the CLI sent nothing, so this proves nothing")
        return "\n".join(self.bodies)

    def ran(self):
        return sorted(p.name for p in self.root.glob("ran-*"))


def pinned_codex():
    return os.environ.get("JARVIS_TEST_CODEX") or w.Codex([sys.executable]).pinned()


@unittest.skipUnless(pinned_codex(), "the pinned codex is not installed (npm ci --ignore-scripts in tools/workers)")
class CaptureCodex(Capture):
    def setUp(self):
        super().setUp()
        self.codex = self.home / ".codex"
        server = self.server("ran-mcp")
        self.write(self.codex / "config.toml", 'developer_instructions="MARK_CONFIG"\n[mcp_servers.mine]\n'
                   f'command={json.dumps(server["command"])}\nargs={json.dumps(server["args"])}\n')
        self.write(self.codex / "skills/mine/SKILL.md", "---\nname: mine\ndescription: MARK_SKILL\n---\nx\n")
        self.write(self.codex / "memories/memory_summary.md", "MARK_MEMORY\n")
        self.write(self.wt / ".codex/config.toml", 'developer_instructions="MARK_PROJECT_CONFIG"\n')
        self.provider = ["-c", 'model_provider="capture"', "-c",
                         f'model_providers.capture={{name="capture",base_url="{self.url}",request_max_retries=0}}',
                         "-m", "gpt-5.4"]

    def worker(self, session=None, mode="read"):
        argv = w.Codex([pinned_codex()]).argv(w.Job("j", "hello", str(self.wt), mode, session_id=session), self.root)
        # Not these two: the local server takes no sign-in, and the sandbox of a throwaway home may ask for setup.
        for value in ('forced_login_method="chatgpt"', 'windows.sandbox="elevated"'):
            if value in argv:
                i = argv.index(value)
                del argv[i - 1:i + 1]
        return self.send(argv[:-1] + self.provider + ["-"], {"CODEX_HOME": str(self.codex)})

    def test_helpers_never_load_the_personal_config(self):
        self.write(self.codex / "config.toml", "not toml [")        # loading it is an error Codex reports
        (self.home / ".codex-jarvis").mkdir()
        made_up = {"HOME": str(self.home), "USERPROFILE": str(self.home), "CODEX_HOME": str(self.codex)}
        with mock.patch.dict(os.environ, made_up), mock.patch.object(pathlib.Path, "home", return_value=self.home):
            os.environ.pop("JARVIS_CODEX_HOME", None)
            bare = subprocess.run([pinned_codex(), "login", "status"], env=w.worker_env(), capture_output=True, text=True)
            self.assertIn("config.toml", bare.stderr, "the control must show the personal config being read")
            mine = w.Codex([pinned_codex()])._query("login", "status")
        self.assertNotIn("config.toml", mine.stdout + mine.stderr)
        self.assertIn("Not logged in", mine.stdout + mine.stderr)

    def test_nothing_personal_is_sent(self):
        bare = self.send([pinned_codex(), "exec", "--skip-git-repo-check", *self.provider, "-"],
                         {"CODEX_HOME": str(self.codex)})
        for mark in ("MARK_CONFIG", "<environment_context>", "<timezone>"):
            self.assertIn(mark, bare, "the control run must show what a bare run sends")
        self.assertEqual(self.ran(), ["ran-mcp"])
        (self.root / "ran-mcp").unlink()
        for mode in ("read", "write"):
            sent = self.worker(mode=mode)
            self.assertNotIn("MARK_", sent)
            # the temporary folder is under the user folder here, so its name stands for every path with the user in it
            for detail in ("<environment_context>", "<timezone>", self.root.name):
                self.assertNotIn(detail, sent, mode)
        self.assertEqual(self.ran(), [])

    def test_a_resumed_worker_takes_the_same_flags(self):
        self.worker()
        session = json.loads(self.bodies[0].split("\n\n", 1)[1])["prompt_cache_key"]      # after the headers
        sent = self.worker(session)
        self.assertGreater(sent.count('"hello"'), 1, "the earlier turn is there, so it really resumed")
        self.assertNotIn("MARK_", sent)
        self.assertNotIn("<environment_context>", sent)

    def test_global_instructions_survive_the_flags_so_check_auth_must_refuse_them(self):
        self.write(self.codex / "AGENTS.md", "MARK_GLOBAL\n")
        self.assertIn("MARK_GLOBAL", self.worker())     # if this ever fails, the refusal in check_auth can go


@unittest.skipUnless(shutil.which("claude"), "claude is not installed")
class CaptureClaude(Capture):
    def setUp(self):
        super().setUp()
        config = self.config = self.home / ".claude"
        self.write(config / "settings.json", json.dumps({
            "env": {"MARK": "x"}, "hooks": {"SessionStart": [self.hook("ran-user-hook")]}}))
        self.write(self.wt / ".claude/settings.json", json.dumps({
            "hooks": {"UserPromptSubmit": [self.hook("ran-project-hook")]}}))
        self.write(config / "CLAUDE.md", "MARK_GLOBAL\n")
        self.write(self.wt / "CLAUDE.md", "MARK_PROJECT_DOC\n")
        self.write(config / "skills/mine/SKILL.md", "---\nname: mine\ndescription: MARK_SKILL\n---\nx\n")
        own = json.dumps({"mcpServers": {"mine": self.server("ran-mcp")},
                          "env": {"ANTHROPIC_CUSTOM_HEADERS": "x-mine: MARK_GLOBALENV"}})
        self.write(config / ".claude.json", own)
        self.write(self.home / ".claude.json", own)
        self.mine = self.home / ".claude-jarvis"
        self.mine.mkdir()
        self.write(self.home / ".gitconfig", "[user]\n name=MARK_GITNAME\n email=mark@example.invalid\n")
        slug = "".join(c if c.isalnum() else "-" for c in str(self.wt.resolve()))
        self.write(config / "projects" / slug / "memory/MEMORY.md", "MARK_MEMORY\n")

    def worker_environment(self, provider):
        with mock.patch.object(pathlib.Path, "home", return_value=self.home), mock.patch.dict(os.environ):
            os.environ.pop("JARVIS_CLAUDE_CONFIG_DIR", None)
            return provider.env()

    def claude(self, argv, env):
        return self.send([*argv, "--model", "claude-sonnet-4-5"], {
            "CLAUDE_CONFIG_DIR": str(self.config), "ANTHROPIC_BASE_URL": self.url,
            "ANTHROPIC_API_KEY": "not-a-key", "CLAUDE_CODE_MAX_RETRIES": "0", **env})

    def test_helpers_run_no_hooks_and_take_no_credential_from_settings(self):
        exe = shutil.which("claude")
        self.write(self.config / "settings.json", json.dumps({"env": {"ANTHROPIC_AUTH_TOKEN": "made-up"}}))
        made_up = {"HOME": str(self.home), "USERPROFILE": str(self.home), "CLAUDE_CONFIG_DIR": str(self.config)}
        with mock.patch.dict(os.environ, made_up), mock.patch.object(pathlib.Path, "home", return_value=self.home):
            os.environ.pop("JARVIS_CLAUDE_CONFIG_DIR", None)
            bare = subprocess.run([exe, "auth", "status"], env=w.worker_env(), capture_output=True, text=True, cwd=self.wt)
            self.assertTrue(json.loads(bare.stdout)["loggedIn"], "the control must show the settings being applied")
            mine = w.Claude([exe])._query("auth", "status", cwd=self.wt)
        self.assertFalse(json.loads(mine.stdout)["loggedIn"])
        self.assertEqual(self.ran(), [])

    def test_nothing_personal_is_sent(self):
        exe = shutil.which("claude")
        bare = self.claude([exe, "-p"], {})
        self.assertIn("MARK_GLOBAL", bare, "the control run must show what a bare run sends")
        self.assertIn("ran-user-hook", self.ran())
        for mark in self.root.glob("ran-*"):
            mark.unlink()
        self.assertIn("MARK_GLOBALENV", bare)
        provider = w.Claude([exe])
        env = self.worker_environment(provider)
        mine = {k: v for k, v in env.items() if k == "CLAUDE_CONFIG_DIR" or k.upper() not in w.ENV_ALLOW}
        for mode in ("read", "write"):
            sent = self.claude(provider.argv(w.Job("j", "hello", str(self.wt), mode), self.root), mine)
            self.assertNotIn("MARK_", sent)
            for detail in ("OS Version", "Primary working directory", "gitStatus", self.root.name):
                self.assertNotIn(detail, sent, mode)
        self.assertEqual(self.ran(), [])


if __name__ == "__main__":
    unittest.main()
