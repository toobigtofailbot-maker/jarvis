"""The free-model gate against a scripted router: what may leave, where it may go, and what is kept."""
import http.server, json, os, pathlib, sys, tempfile, threading, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from jarvis import delegate
from jarvis.capability import Denied


class Router(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        call = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["params"]
        self.server.seen.append((call["name"], call["arguments"], self.headers["Authorization"]))
        if call["name"] == "ask_freellmapi" and self.server.on_ask:
            self.server.on_ask()
        if self.server.redirect:
            self.send_response(307)
            self.send_header("Location", self.server.redirect)
            self.end_headers()
            return
        data = {"healthcheck": {"router_version": self.server.version, "catalog": {"version": self.server.catalog}},
                "provider_list": [{"platform": p} for p in self.server.providers],
                "routing_info": {"strategy": self.server.strategy},
                "ask_freellmapi": {"answer": "ready", "routed_via": self.server.routed, "usage": {"total_tokens": 3}}}[call["name"]]
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": json.dumps(data)}]}}).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def made_up(text):
    """An invented secret, joined only when the test runs so that a secret scanner finds nothing to match."""
    return text.replace("~", "")


class Gate(unittest.TestCase):
    def setUp(self):
        self.router = http.server.HTTPServer(("127.0.0.1", 0), Router)
        self.router.seen, self.router.redirect, self.router.catalog = [], None, "2026.12"
        self.router.version, self.router.providers = delegate.config()["version"], ["groq"]
        self.router.routed = "groq/openai/gpt-oss-120b"
        self.router.strategy, self.router.on_ask = "smartest", None
        threading.Thread(target=self.router.serve_forever, daemon=True).start()
        self.addCleanup(self.router.server_close)
        self.addCleanup(self.router.shutdown)
        env = mock.patch.dict(os.environ, {"FREELLMAPI_URL": f"http://127.0.0.1:{self.router.server_port}",
                                           "FREELLMAPI_KEY": "test-router-key", "HTTP_PROXY": "http://192.0.2.1:9", "NO_PROXY": "", "no_proxy": ""})
        env.start()
        self.addCleanup(env.stop)
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.state = tmp.name

    def audit(self, d):
        with d.caps.registry.tx() as t:
            return [(a, json.loads(x)) for a, x in t.execute("SELECT action,detail FROM audit WHERE action LIKE 'delegate%' ORDER BY seq")]

    def admitted(self):
        d = delegate.Delegate(self.state)
        d.admit()
        self.router.seen.clear()
        with d.caps.registry.tx() as t:
            t.execute("DELETE FROM audit WHERE action LIKE 'delegate%'")        # the probe's receipts
        return d

    def prompts(self):
        return [a["prompt"] for name, a, _ in self.router.seen if name == "ask_freellmapi"]

    def test_answers_and_records_no_prompt_text(self):
        d = self.admitted()
        self.assertEqual(d.ask("Name three HTTP verbs.", shareable=True)["answer"], "ready")
        rows = self.audit(d)
        self.assertEqual([a for a, _ in rows], ["delegate-send", "delegate"])
        self.assertEqual(rows[1][1]["routed_via"], "groq/openai/gpt-oss-120b")
        self.assertNotIn("HTTP verbs", json.dumps(rows))

    def test_report_and_ratings(self):
        d = self.admitted()
        first = d.ask("Name three HTTP verbs.", shareable=True)["id"]
        d.rate(first, "edited")
        d.rate(first, "used")
        self.assertEqual(d.report(), {"sent": 1, "failed": 0, "providers": {"groq": {"answered": 1, "tokens": 3}},
                                      "rated": {"used": 1, "edited": 0, "redone": 0}})
        for unknown in ("", None, "0000000000", first[:8]):
            with self.assertRaisesRegex(Denied, "no answered call"):
                d.rate(unknown, "used")
        with self.assertRaisesRegex(Denied, "what became"):
            d.rate(first, None)
        d.ask("Name three HTTP verbs.", shareable=True)        # the same text again is its own call
        self.assertEqual(d.report()["sent"], 2)

    def test_values_held_on_this_host_never_leave(self):
        self.admitted()
        with tempfile.TemporaryDirectory() as root:
            (pathlib.Path(root) / ".env").write_text('# note\nSOMETHING=plain words here  # why\nOTHER="kept # whole"  # why\n', encoding="utf-8")
            with mock.patch.object(delegate, "ROOT", pathlib.Path(root)):
                held = made_up("quiet~-badger~-7")
                with mock.patch.dict(os.environ, {"MY_TOKEN": held}):
                    for text in ("see plain words here", "it was kept # whole", f"the value {held} works", "key test-router-key"):
                        with self.subTest(text=text), self.assertRaisesRegex(Denied, "held on this host"):
                            delegate.screen(text, 100)
                (pathlib.Path(root) / ".env").write_text("A=b", encoding="utf-16")
                with self.assertRaisesRegex(Denied, "cannot be read"):
                    delegate.screen("harmless", 100)
        self.assertEqual(self.router.seen, [])

    def test_key_comes_from_the_ignored_env_file_when_unset(self):
        with tempfile.TemporaryDirectory() as root:
            (pathlib.Path(root) / ".env").write_text("OTHER=1\nFREELLMAPI_KEY=from-file\n", encoding="utf-8")
            with mock.patch.object(delegate, "ROOT", pathlib.Path(root)):
                self.assertEqual(delegate.router_key(), "test-router-key")
                del os.environ["FREELLMAPI_KEY"]
                self.assertEqual(delegate.router_key(), "from-file")

    def test_nothing_is_sent_before_admission(self):
        with self.assertRaisesRegex(Denied, "not admitted"):
            delegate.Delegate(self.state).ask("Hello", shareable=True)
        self.assertEqual(self.router.seen, [])

    def test_nothing_is_sent_unless_declared_public_and_clean(self):
        d = self.admitted()
        with self.assertRaisesRegex(Denied, "declare that"):
            d.ask("Hello")
        for text in map(made_up, (
                "-----BEGIN RSA PRIVATE~ KEY-----", "use gs~k_abcdefgh~ijklmnop1234", "pass~word = hunter2~hunter2",
                "mail someone~@example.org", r"open C:\Users\someone\notes", "see /home/someone/x", "x" * 20001, " ",
                '{"api~_key": "abcdef~1234567890"}', '{"pass~word": "hunter2~hunter2"}', "AWS_SEC~RET_ACCESS_KEY=abcd/~efgh1234",
                "FREELLMAPI_ENCRYPTION_K~EY=" + "0a" * 32, "0a" * 16 + ":" + "Ab1_" * 10, "ey~JhbGciOiJI.ey~JzdWIiOiIx.sig",
                "Authori~zation: Basic dXNl~cjpwYXNz", "-----BEGIN PGP PRIVATE~ KEY BLOCK-----", "postgres://u:p~w@localhost/db",
                "/root/.ssh/config", "the Poly~market strategy", 'pass~word: str = "Tr0ub~4dor&3xyz"', 'api~_key: str = "Zx9Kq~2Lm8Pw4"',
                'os.environ["API~_KEY"] = "Zx9Kq~2Lm8Pw4"', "DB_PA~SS=Zx9Kq~2Lm8", "PW~D=Zx9Kq~2Lm8", "SIGNING_K~EY=Zx9Kq~2Lm8",
                'pass~word = "correct horse battery"', "redis://:Zx9Kq~2Lm8@localhost", "cu~rl -u admin:Zx9Kq~2Lm8Pw4",
                "gl~pat-" + "a1B2" * 5, 'os.getenv("API~_KEY", "Zx9Kq~2Lm8Pw4")', "C:\\\\Users\\\\name\\\\notes",
                "write down the seed phrase", "tool --pass~word Zx9~Kq2", 'pass~word := "Zx9Kq~2Lm8Pw4"', 'if pass~word == "Zx9Kq~2Lm8Pw4":',
                "'pass~word' => 'Zx9Kq~2Lm8Pw4'", "<pass~word>Zx9Kq~2Lm8</pass~word>", "login bob pass~word Zx9Kq~2Lm8Pw4",
                "bad \udcff byte")):
            with self.subTest(text=text[:30]), self.assertRaises(Denied):
                d.ask(text, shareable=True)
        self.assertEqual(self.router.seen, [])

    def test_unreviewed_provider_in_the_router_stops_the_send(self):
        d = self.admitted()
        for providers in (["groq", "mistral"], ["custom"], []):
            self.router.providers = providers
            with self.subTest(providers=providers), self.assertRaises(Denied):
                d.ask("Hello", shareable=True)
        self.assertEqual(self.prompts(), [])

    def test_answer_from_an_unreviewed_route_is_discarded(self):
        d = self.admitted()
        self.router.providers = ["groq", "openrouter"]
        self.router.routed = "openrouter/z-ai/glm-5.3:free"
        self.assertEqual(d.ask("Hello", shareable=True)["answer"], "ready")
        with d.caps.registry.tx() as t:
            t.execute("DELETE FROM audit")
        for route in ("mistral/large", "openrouter/z-ai/glm-5.3", "cache", None):
            self.router.routed = route
            with self.subTest(route=route), self.assertRaisesRegex(Denied, "discarded"):
                d.ask("Hello", shareable=True)
        self.assertEqual([a for a, _ in self.audit(d)], ["delegate-send", "delegate-failed"] * 4)

    def test_a_paid_looking_route_does_not_get_admitted(self):
        self.router.providers, self.router.routed = ["openrouter"], "openrouter/z-ai/glm-5.3"
        d = delegate.Delegate(self.state)
        with self.assertRaisesRegex(Denied, "discarded"):
            d.admit()
        self.assertIsNone(d.caps.status("freellmapi", delegate.config()["version"]))

    def test_nothing_is_sent_before_the_first_model_list(self):
        d = self.admitted()
        self.router.catalog = None
        with self.assertRaisesRegex(Denied, "model list"):
            d.ask("Hello", shareable=True)
        self.assertEqual(self.prompts(), [])

    def test_compose_runs_the_reviewed_image(self):
        compose = (delegate.ROOT / "infra/freellmapi.compose.yaml").read_text(encoding="utf-8")
        self.assertIn(f"image: {delegate.config()['image']}\n", compose)
        self.assertIn(f":v{delegate.config()['version']}@sha256:", delegate.config()["image"])

    def test_other_router_version_is_refused(self):
        d = self.admitted()
        self.router.version = "9.9.9"
        with self.assertRaisesRegex(Denied, "reviewed version"):
            d.ask("Hello", shareable=True)
        self.assertEqual(self.prompts(), [])

    def test_router_must_be_local_and_may_not_redirect(self):
        d = self.admitted()
        with mock.patch.dict(os.environ, {"FREELLMAPI_URL": "http://192.0.2.1:3001"}):
            with self.assertRaisesRegex(Denied, "on this host"):
                d.ask("Hello", shareable=True)
        self.router.redirect = "http://192.0.2.1/mcp"
        with self.assertRaisesRegex(Denied, "HTTP 307"):
            d.ask("Hello", shareable=True)

    def test_other_project_has_no_grant(self):
        with self.assertRaisesRegex(Denied, "not granted"):
            delegate.Delegate(self.state, "sandbox").admit()
        self.assertEqual(self.router.seen, [])

    def test_disable_revoke_and_config_change(self):
        d = self.admitted()
        c = delegate.config()
        with mock.patch.object(delegate, "config", lambda: {**c, "max_prompt_chars": 1}):
            with self.assertRaisesRegex(Denied, "config changed"):
                d.ask("Hello", shareable=True)
        d.caps.retire("freellmapi", "disabled", "test")
        with self.assertRaisesRegex(Denied, "is disabled; do the task without it"):
            d.ask("Hello", shareable=True)
        with self.assertRaisesRegex(Denied, "only the owner"):
            d.admit()
        with mock.patch.object(delegate, "config", lambda: {**c, "version": "9"}):
            with self.assertRaisesRegex(Denied, "only the owner"):
                d.admit()
        d.admit(reenable=True)
        d.admit()
        d.caps.retire("freellmapi", "disabled", "test")
        d.caps.retire("freellmapi", "revoked", "test")
        with self.assertRaisesRegex(Denied, "revoked"):
            d.admit()

    def test_disable_and_revoke_reach_every_version(self):
        d = self.admitted()
        c = delegate.config()
        newer = {**c, "version": "9"}
        self.router.version = "9"
        with mock.patch.object(delegate, "config", lambda: newer):
            d.admit()
            d.caps.retire("freellmapi", "disabled", "test")
        self.router.version = c["version"]
        with self.assertRaisesRegex(Denied, "disabled"):
            d.ask("Hello", shareable=True)
        self.router.version = "9"
        with mock.patch.object(delegate, "config", lambda: newer):
            d.admit(reenable=True)          # one version stays disabled, one is active
            d.caps.retire("freellmapi", "revoked", "test")
            self.assertEqual([d.caps.status("freellmapi", v) for v in (c["version"], "9")], ["revoked", "revoked"])

    def test_decision_routing_stops_the_send(self):
        d = self.admitted()
        for strategy in ("decision", None):
            self.router.strategy = strategy
            with self.subTest(strategy=strategy), self.assertRaisesRegex(Denied, "routing strategy"):
                d.ask("Hello", shareable=True)
        self.assertEqual(self.prompts(), [])

    def test_disable_during_admission_holds(self):
        d = self.admitted()
        newer = {**delegate.config(), "version": "9"}
        self.router.version = "9"
        self.router.on_ask = lambda: d.caps.retire("freellmapi", "disabled", "test")
        with mock.patch.object(delegate, "config", lambda: newer):
            with self.assertRaisesRegex(Denied, "only the owner"):
                d.admit()
        self.assertIsNone(d.caps.status("freellmapi", "9"))

    def test_revoking_a_disabled_version_keeps_the_hold(self):
        d = self.admitted()
        d.caps.retire("freellmapi", "disabled", "test")
        d.caps.retire("freellmapi", "revoked", "test")
        self.router.version = "9"
        with mock.patch.object(delegate, "config", lambda: {**delegate.json.loads(delegate.CONFIG.read_text()), "version": "9"}):
            with self.assertRaisesRegex(Denied, "only the owner"):
                d.admit()
        self.assertEqual(self.router.seen, [])

    def test_the_admission_probe_leaves_receipts(self):
        d = delegate.Delegate(self.state)
        d.admit()
        self.assertEqual([(a, x["probe"]) for a, x in self.audit(d)], [("delegate-send", True), ("delegate", True)])
        self.router.routed = "mistral/large"
        with self.assertRaisesRegex(Denied, "discarded"):
            d.admit()
        self.assertEqual([a for a, _ in self.audit(d)][2:], ["delegate-send", "delegate-failed"])
        self.assertEqual((d.report()["sent"], d.report()["failed"]), (2, 1))

    def test_service_stays_out_of_the_sandbox_lock(self):
        d = self.admitted()
        self.assertEqual(d.caps.export(), [])
        with self.assertRaisesRegex(Denied, "service"):
            d.caps.run("freellmapi", self.state)


if __name__ == "__main__":
    unittest.main()
