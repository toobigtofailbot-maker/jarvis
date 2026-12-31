"""Kernel-level isolation of a real running stack. Every denial has a positive control."""
import pathlib, subprocess, sys, tempfile, unittest, uuid

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import stack
from jarvis.client import Client, GatewayError

DB = "/state/hermes/kanban/boards/jarvis/kanban.db"


class Isolation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.state = pathlib.Path(cls.tmp.name).resolve()
        cls.opts = {"stack": "jarvis-iso-" + uuid.uuid4().hex[:6], "port": 0}
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.addClassCleanup(lambda: stack.compose(cls.state, "down", "-v", "-t", "1", capture_output=True, **cls.opts))
        stack.keys(cls.state)
        stack.compose(cls.state, "up", "-d", "--wait", capture_output=True, **cls.opts)
        cls.connect()

    @classmethod
    def connect(cls):
        port = stack.compose(cls.state, "port", "gateway", "8787", capture_output=True, text=True, **cls.opts).stdout
        cls.url = "http://" + port.strip()

    def client(self, name):
        return Client(self.url, (self.state / "tokens" / name).read_text())

    def py(self, service, code, user=None):
        """Run Python in a service; returns its output, or the exception name."""
        code = "try:\n" + "\n".join("  " + l for l in code.splitlines()) + "\nexcept BaseException as e:\n  print('!'+type(e).__name__)"
        r = stack.compose(self.state, "exec", "-T", *(["-u", user] if user else []), service, "python", "-c", code,
                          capture_output=True, text=True, **self.opts)
        return r.stdout.strip()

    def denied(self, out, *names):
        self.assertIn(out, ["!" + n for n in names])

    def test_identities_are_distinct_and_unprivileged(self):
        code = ("import os\ns=open('/proc/self/status').read()\n"
                "print(os.getuid(), [l.split()[1] for l in s.splitlines() if l[:6] in ('CapEff','CapBnd','NoNewP')], os.path.exists('/var/run/docker.sock'))")
        got = {s: self.py(s, code) for s in ("gateway", "worker-a", "worker-b", "verifier-a")}
        zero = "['0000000000000000', '0000000000000000', '1'] False"
        self.assertEqual(got, {"gateway": f"10001 {zero}", "worker-a": f"11001 {zero}",
                               "worker-b": f"11002 {zero}", "verifier-a": f"12001 {zero}"})

    def test_native_database_is_reachable_only_by_control(self):
        self.assertEqual(self.py("gateway", f"print(open('{DB}','rb').read(6))"), "b'SQLite'")
        for service in ("worker-a", "worker-b", "verifier-a"):
            self.denied(self.py(service, f"open('{DB}','rb')"), "FileNotFoundError")
        # Same container, other uid: denied by the kernel, not by a missing mount.
        for path in (DB, "/state/control.sqlite"):
            self.denied(self.py("gateway", f"open('{path}','rb')", "11001"), "PermissionError")
        create = ("from hermes_cli import kanban_db as k, kanban_db_connect as c\n"
                  "with c.connect_closing(board='jarvis') as x: print(k.create_task(x,title='bypass'))")
        self.assertTrue(self.py("gateway", create, "11001").startswith("!"))
        self.denied(self.py("gateway", "import os,signal\nos.kill(1,signal.SIGTERM)", "11001"), "PermissionError")
        self.assertEqual(self.client("maker-a").call("tasks")["tasks"], [])

    def test_workspaces_and_secrets_do_not_cross(self):
        for me, other in (("a", "b"), ("b", "a")):
            svc = f"worker-{me}"
            self.assertEqual(self.py(svc, f"open('/work/{me}/f','w').write('x')\nprint(open('/work/{me}/f').read())"), "x")
            self.assertEqual(self.py(svc, f"print(len(open('/run/secrets/maker-{me}').read()))"), "43")
            self.denied(self.py(svc, f"import os\nos.listdir('/work/{other}')"), "PermissionError")
            self.denied(self.py(svc, f"open('/run/secrets/maker-{other}')"), "FileNotFoundError")
            self.denied(self.py(svc, "open('/run/secrets/principals')"), "FileNotFoundError")
            self.denied(self.py(svc, "open('/opt/jarvis/x','w')"), "OSError", "PermissionError")
        self.assertEqual(self.py("verifier-a", "import os\nprint(os.listdir('/run/secrets') if os.path.exists('/run/secrets') else [])"), "[]")

    def test_network_reaches_only_the_gateway(self):
        dial = "import socket\nsocket.create_connection(({!r},{}),3).close()\nprint('open')"
        self.assertEqual(self.py("worker-a", dial.format("gateway", 8787)), "open")
        for host, port in (("worker-b", 8787), ("1.1.1.1", 443), ("github.com", 443), ("host.docker.internal", 445)):
            self.assertTrue(self.py("worker-a", dial.format(host, port)).startswith("!"), host)
        self.assertTrue(self.py("verifier-a", dial.format("gateway", 8787)).startswith("!"))

    def test_gateway_has_no_route_out(self):
        host = subprocess.run(["docker", "info", "--format", "{{.OperatingSystem}}"], capture_output=True, text=True).stdout
        if "Docker Desktop" in host:
            self.skipTest("Docker Desktop's VM NATs even without masquerading; enforced on native Linux only")
        self.assertTrue(self.py("gateway", "import socket\nsocket.create_connection(('1.1.1.1',443),3)\nprint('open')").startswith("!"))

    def test_credentials_bind_project_and_role(self):
        b = self.client("ingress-b").call("events", {"source": "t", "event": "1", "payload": {"title": "b only"}})["task"]
        call = ("import sys\nsys.path.insert(0,'/opt/jarvis')\nfrom jarvis.client import Client\n"
                "c=Client('http://gateway:8787',{token},retries=0)\nprint(c.call({path!r},{body}))")
        own = "open('/run/secrets/maker-a').read()"
        self.assertEqual(self.py("worker-a", call.format(token=own, path="claims", body={"worker": "w"})), "{'task': None}")
        for token, path, body in ((own, f"tasks/{b}", None), ("'forged'", "tasks", None),
                                  (own, "events", {"source": "x", "event": "x", "payload": {"title": "x"}})):
            self.denied(self.py("worker-a", call.format(token=token, path=path, body=body)), "GatewayError")
        self.assertEqual([t["id"] for t in self.client("maker-b").call("tasks")["tasks"]], [b])

    def test_zz_rotated_token_is_revoked_and_state_survives(self):
        before = self.client("operator-b").call("tasks")
        old = self.client("maker-a")
        old.call("tasks")
        stack.keys(self.state, ["maker-a"])
        stack.compose(self.state, "up", "-d", "--wait", "--force-recreate", capture_output=True, **self.opts)
        self.connect()
        with self.assertRaises(GatewayError) as e:
            Client(self.url, old._token).call("tasks")
        self.assertEqual(e.exception.status, 401)
        self.client("maker-a").call("tasks")
        self.assertEqual(self.client("operator-b").call("tasks"), before)

    def test_zz_backup_restores_into_an_empty_stack(self):
        self.client("ingress-b").call("events", {"source": "t", "event": "keep", "payload": {"title": "kept"}})
        before, archive = self.client("operator-b").call("tasks"), self.state / "backup.tgz"
        stack.backup(self.state, archive, **self.opts)
        fresh = {"stack": self.opts["stack"] + "-r", "port": 0}
        self.addCleanup(lambda: stack.compose(self.state, "down", "-v", "-t", "1", capture_output=True, **fresh))
        stack.restore(self.state, archive, **fresh)
        with self.assertRaises(subprocess.CalledProcessError):
            stack.restore(self.state, archive, **fresh)
        stack.compose(self.state, "up", "-d", "--wait", "gateway", capture_output=True, **fresh)
        port = stack.compose(self.state, "port", "gateway", "8787", capture_output=True, text=True, **fresh).stdout.strip()
        other = Client("http://" + port, (self.state / "tokens/ingress-b").read_text())
        self.assertEqual(other.call("tasks"), before)
        again = other.call("events", {"source": "t", "event": "keep", "payload": {"title": "kept"}})
        self.assertFalse(again["created"])      # deduplication survives recovery


if __name__ == "__main__":
    unittest.main()
