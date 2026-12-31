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
        if self.server.redirect:
            self.send_response(307)
            self.send_header("Location", self.server.redirect)
            self.end_headers()
            return
        data = {"healthcheck": {"router_version": self.server.version},
                "provider_list": [{"platform": p} for p in self.server.providers],
                "ask_freellmapi": {"answer": "ready", "routed_via": self.server.routed, "usage": {"total_tokens": 3}}}[call["name"]]
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": json.dumps(data)}]}}).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Gate(unittest.TestCase):
    def setUp(self):
        self.router = http.server.HTTPServer(("127.0.0.1", 0), Router)
        self.router.seen, self.router.redirect = [], None
        self.router.version, self.router.providers = delegate.config()["version"], ["groq"]
        self.router.routed = "groq/openai/gpt-oss-120b"
        threading.Thread(target=self.router.serve_forever, daemon=True).start()
        self.addCleanup(self.router.server_close)
        self.addCleanup(self.router.shutdown)
        env = mock.patch.dict(os.environ, {"FREELLMAPI_URL": f"http://127.0.0.1:{self.router.server_port}",
                                           "FREELLMAPI_KEY": "test-router-key", "HTTP_PROXY": "http://192.0.2.1:9"})
        env.start()
        self.addCleanup(env.stop)
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.state = tmp.name

    def admitted(self):
        d = delegate.Delegate(self.state)
        d.admit()
        self.router.seen.clear()
        return d

    def prompts(self):
        return [a["prompt"] for name, a, _ in self.router.seen if name == "ask_freellmapi"]

    def test_answers_and_records_no_prompt_text(self):
        d = self.admitted()
        self.assertEqual(d.ask("Name three HTTP verbs.", public=True)["answer"], "ready")
        with d.caps.registry.tx() as t:
            rows = [r[0] for r in t.execute("SELECT detail FROM audit WHERE action='delegate'")]
        self.assertEqual(json.loads(rows[0])["routed_via"], "groq/openai/gpt-oss-120b")
        self.assertNotIn("HTTP verbs", rows[0])

    def test_nothing_is_sent_before_admission(self):
        with self.assertRaisesRegex(Denied, "not admitted"):
            delegate.Delegate(self.state).ask("Hello", public=True)
        self.assertEqual(self.router.seen, [])

    def test_nothing_is_sent_unless_declared_public_and_clean(self):
        d = self.admitted()
        with self.assertRaisesRegex(Denied, "declared public"):
            d.ask("Hello")
        for text in ("-----BEGIN RSA PRIVATE KEY-----", "use gsk_abcdefghijklmnop1234", "password = hunter2hunter2",
                     "mail someone@example.org", r"open C:\Users\someone\notes", "see /home/someone/x", "x" * 20001, " "):
            with self.subTest(text=text[:30]), self.assertRaises(Denied):
                d.ask(text, public=True)
        self.assertEqual(self.router.seen, [])

    def test_unreviewed_provider_in_the_router_stops_the_send(self):
        d = self.admitted()
        for providers in (["groq", "google"], ["custom"], []):
            self.router.providers = providers
            with self.subTest(providers=providers), self.assertRaises(Denied):
                d.ask("Hello", public=True)
        self.assertEqual(self.prompts(), [])

    def test_answer_from_an_unreviewed_route_is_discarded(self):
        d = self.admitted()
        self.router.routed = "google/gemini"
        with self.assertRaisesRegex(Denied, "discarded"):
            d.ask("Hello", public=True)

    def test_other_router_version_is_refused(self):
        d = self.admitted()
        self.router.version = "9.9.9"
        with self.assertRaisesRegex(Denied, "reviewed version"):
            d.ask("Hello", public=True)
        self.assertEqual(self.prompts(), [])

    def test_router_must_be_local_and_may_not_redirect(self):
        d = self.admitted()
        with mock.patch.dict(os.environ, {"FREELLMAPI_URL": "http://192.0.2.1:3001"}):
            with self.assertRaisesRegex(Denied, "on this host"):
                d.ask("Hello", public=True)
        self.router.redirect = "http://192.0.2.1/mcp"
        with self.assertRaisesRegex(Denied, "HTTP 307"):
            d.ask("Hello", public=True)

    def test_other_project_has_no_grant(self):
        with self.assertRaisesRegex(Denied, "not granted"):
            delegate.Delegate(self.state, "sandbox").admit()
        self.assertEqual(self.router.seen, [])

    def test_disable_revoke_and_config_change(self):
        d = self.admitted()
        c = delegate.config()
        with mock.patch.object(delegate, "config", lambda: {**c, "max_prompt_chars": 1}):
            with self.assertRaisesRegex(Denied, "config changed"):
                d.ask("Hello", public=True)
        d.caps.retire("freellmapi", "disabled", "test")
        with self.assertRaisesRegex(Denied, "not admitted"):
            d.ask("Hello", public=True)
        d.admit()
        d.admit()
        d.caps.retire("freellmapi", "revoked", "test")
        with self.assertRaisesRegex(Denied, "revoked"):
            d.admit()

    def test_service_stays_out_of_the_sandbox_lock(self):
        d = self.admitted()
        self.assertEqual(d.caps.export(), [])
        with self.assertRaisesRegex(Denied, "service"):
            d.caps.run("freellmapi", self.state)


if __name__ == "__main__":
    unittest.main()
