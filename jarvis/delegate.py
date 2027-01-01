"""Send a small task on public or JARVIS project text to a free model through a self-hosted FreeLLMAPI router.

admit -> (every call) registry status, pinned config, data screen, provider preflight -> answer -> receipt.

Speaks only the router's own MCP endpoint, on loopback. The router holds the provider keys; this holds
none of them. What it returns is untrusted text: advice for a session, never evidence or a verdict.
"""
import argparse, hashlib, http.client, json, os, re, sys, urllib.error, urllib.parse, urllib.request, uuid

from .capability import ROOT, Capabilities, Denied, outside_scope
from .control import digest

CONFIG = ROOT / "config/freellmapi.json"
LOOPBACK = ("127.0.0.1", "localhost", "::1")
VERDICTS = ("used", "edited", "redone")

# A backstop for mistakes, not proof that text may be shared: the caller's declaration is the first control.
SENSITIVE = [(name, re.compile(pattern)) for name, pattern in (
    ("private key", r"-----BEGIN [A-Z ]*PRIVATE KEY( BLOCK)?-----"),
    ("access token", r"\b(sk-|gsk_|ghp_|gho_|glpat-|github_pat_|freellmapi-|AKIA|AIza|xox[abp]-)[A-Za-z0-9_\-]{12,}|\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"),
    ("authorization header", r"(?i)\bauthorization\s*:\s*\S+|\bbearer\s+[A-Za-z0-9._+/=\-]{16,}|(^|\s)(-u|--user)[\s=]+[\"']?[^\s:\"']+:[^\s\"']+"),
    # name, then optionally a closing quote or bracket and a type annotation, then a quoted or a long bare value
    ("secret assignment", r"(?i)(password|passwd|passphrase|pwd|_pass(?![a-z])|secret|token|credential|api[_-]?key|(access|encryption|private|signing|auth|client)[_-]?key)"
                          r"[A-Za-z0-9_]*[\"']?\]?(\s*:\s*[A-Za-z_][\w\[\]|. ]*?)?\s*(:=|==|!=|=>|[=:])\s*([\"'][^\"'\n]{4,}[\"']|[^\s\"']{6,})"),
    ("secret argument", r"(?i)(^|\s)--(password|passwd|token|secret|api-?key)[\s=]+[\"']?(?![-$<{])[^\s\"']{4,}"),
    ("secret in markup or netrc", r"(?i)<(password|passwd|secret|token|api[_-]?key)>[^<\n]{4,}<|\blogin\s+\S+\s+password\s+\S+"),
    ("secret default", r"(?i)(getenv|environ\.get)\(\s*[\"'][^\"']*(key|token|secret|passw|pwd)[^\"']*[\"']\s*,\s*[\"'][^\"'\n]{4,}"),
    ("password in a URL", r"(?i)\b[a-z][a-z0-9+.\-]*://[^/\s:@]*:[^/\s@]+@"),
    ("long opaque string", r"\b(?=[A-Za-z0-9_\-]*\d)(?=[A-Za-z0-9_\-]*[A-Za-z])[A-Za-z0-9_\-]{32,}"),
    ("email address", r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"),
    ("trading or wallet material", r"(?i)\bpolymarket|\bseed phrase\b|\bmnemonic phrase\b"),
    ("user home path", r"(?i)([a-z]:\\+users\\+|/home/|/users/|/root/)[A-Za-z0-9._\-]+"),
)]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def dotenv():
    """The ignored .env beside this checkout, if there is one."""
    try:
        lines = (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeError):     # unread values could not be refused, so nothing is sent
        raise Denied(".env exists but cannot be read as UTF-8") from None
    pairs = (x.partition("=") for x in lines)
    return {k.strip(): _value(v.strip()) for k, sep, v in pairs if sep and not k.lstrip().startswith("#")}


def _value(text):
    """A quoted value is what the quotes hold; a bare one ends where a comment starts."""
    quoted = re.match(r"([\"'])(.*?)\1\s*(#.*)?$", text)
    return quoted[2] if quoted else re.split(r"\s+#", text)[0]


def router_key():
    """The router's own key: from the environment, else from .env."""
    if "FREELLMAPI_KEY" in os.environ:
        return os.environ["FREELLMAPI_KEY"]
    return dotenv().get("FREELLMAPI_KEY", "")


def mcp(tool, arguments, timeout=150):
    """One tools/call on the router. Never proxied and never redirected: the prompt stays on this host."""
    url = os.environ.get("FREELLMAPI_URL", "http://127.0.0.1:3001").rstrip("/")
    key = router_key()
    if urllib.parse.urlparse(url).scheme != "http" or urllib.parse.urlparse(url).hostname not in LOOPBACK:
        raise Denied("the router must be on this host")
    if not key:
        raise Denied("FREELLMAPI_KEY is not set")
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": arguments}}
    req = urllib.request.Request(url + "/mcp", json.dumps(body).encode(), {
        "Content-Type": "application/json", "Accept": "application/json", "Authorization": f"Bearer {key}"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)
    try:
        with opener.open(req, timeout=timeout) as r:
            reply = json.loads(r.read(2_000_000))
        if "error" in reply:
            raise Denied("router error: " + str(reply["error"].get("message"))[:300])
        result = reply["result"]
        text = result["content"][0]["text"]
        if result.get("isError"):
            raise Denied(text[:300])
        return json.loads(text)
    except urllib.error.HTTPError as e:
        raise Denied(f"router refused with HTTP {e.code}") from None
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, IndexError, AttributeError) as e:
        raise Denied(f"router unavailable or unreadable: {type(e).__name__}") from None


def config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def preflight(c):
    """The router may fall back to any provider it has a key for, so it may only have reviewed ones."""
    health = mcp("healthcheck", {})
    version = health.get("router_version")
    if version != c["version"]:
        raise Denied(f"router is version {version}, reviewed version is {c['version']}")
    # A new router switches no-key providers on by itself once its first catalog fetch succeeds.
    if not (health.get("catalog") or {}).get("version"):
        raise Denied("the router has not fetched its first model list yet")
    have = {p["platform"] for p in mcp("provider_list", {})}
    if have - set(c["providers"]):
        raise Denied(f"remove unreviewed providers from the router: {sorted(have - set(c['providers']))}")
    if not have:
        raise Denied("the router has no provider key")
    # Under this strategy the router shows part of each prompt to a second model before it picks one.
    if mcp("routing_info", {}).get("strategy") in (None, "decision"):
        raise Denied("set the router's routing strategy to one other than 'decision'")
    return sorted(have)


def local_secrets():
    """Values this host holds: the checkout's .env and variables named like secrets. Refused whatever their shape."""
    values = [v for k, v in os.environ.items() if re.search(r"(?i)key|token|secret|passw|_pass$|credential", k)]
    values += dotenv().values()
    return [v for v in values if len(v) >= 8]


def screen(prompt, limit):
    if not prompt.strip() or len(prompt) > limit:
        raise Denied(f"prompt must hold 1 to {limit} characters")
    try:
        prompt.encode()
    except UnicodeError:
        raise Denied("prompt is not valid text") from None
    found = [name for name, pattern in SENSITIVE if pattern.search(prompt)]
    if any(value in prompt for value in local_secrets()):
        found.append("a secret held on this host")
    if found:
        raise Denied(f"looks confidential: {', '.join(found)}")


def complete(c, prompt):
    got = mcp("ask_freellmapi", {"prompt": prompt, "max_tokens": 2048})
    if not isinstance(got, dict):
        raise Denied("router unavailable or unreadable: not an answer")
    provider = str(got.get("routed_via")).split("/", 1)[0]
    suffix = c["providers"].get(provider, {}).get("model_suffix", "")
    if provider not in c["providers"] or not str(got.get("routed_via")).endswith(suffix):
        raise Denied(f"answer came from an unreviewed route, discarded: {got.get('routed_via')}")
    return got


class Delegate:
    def __init__(self, state, project="jarvis"):
        self.caps = Capabilities(state, project, "delegate")

    def admit(self, reenable=False):
        """Screen against the project's grant, then prove it works with one harmless call."""
        c, caps = config(), self.caps
        registry, scope = caps.registry, caps.scope
        refused = outside_scope(c, scope.project)
        if refused:
            raise Denied("; ".join(refused))
        status = caps.status(c["id"], c["version"])
        if status == "revoked":
            raise Denied("this version was revoked")
        def refuse_if_disabled():
            with registry.tx() as t:        # revoking a disabled version must not lift the hold
                held = t.execute("SELECT 1 FROM capabilities WHERE project=? AND id=? AND status IN ('disabled','revoked')",
                                 (scope.project, c["id"])).fetchone()
            if held and not reenable:
                raise Denied("disabled or revoked by an operator; only the owner re-enables it, with admit --reenable")

        refuse_if_disabled()
        providers = preflight(c)
        probe = self._send(c, "Reply with the single word: ready", probe=True)
        refuse_if_disabled()        # an operator may have disabled it while the router was answering
        if status is None:
            registry.register(scope, c["id"], c["version"], c["source"], c["commit"])
        if status == "active":
            caps._move(c, "disabled", "re-admission")
        if status not in ("screened", "tested"):
            caps._move(c, "screened", "config " + digest(c))
        proof = {"providers": providers, "routed_via": probe["routed_via"], "config": digest(c)}
        registry.save_manifest(scope, c["id"], c["version"], c)
        if status != "tested":
            caps._move(c, "tested", proof)
        caps._move(c, "active", proof)
        return proof

    def ask(self, prompt, shareable=False):
        c, scope = config(), self.caps.scope
        if not shareable:
            raise Denied("declare that this is public or JARVIS project text before it may leave this host")
        status = self.caps.status(c["id"], c["version"])
        if status in ("disabled", "revoked"):
            raise Denied(f"freellmapi is {status}; do the task without it")
        if status != "active":
            raise Denied("freellmapi is not admitted for this project; run: python -m jarvis.delegate admit")
        if self.caps.registry.manifest(scope, c["id"], c["version"]) != c:
            raise Denied("config changed since admission; admit again")
        refused = outside_scope(c, scope.project)
        if refused:
            raise Denied("; ".join(refused))
        screen(prompt, c["max_prompt_chars"])
        preflight(c)
        return self._send(c, prompt)

    def _send(self, c, prompt, **note):
        """One call to a model, with a receipt before it and after it."""
        scope = self.caps.scope
        # Recorded first: an outcome nobody saw must still show that text left.
        sent = {"id": uuid.uuid4().hex[:12], "version": c["version"], "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "chars": len(prompt), **note}
        self.caps.registry.audit(scope, "delegate-send", sent)
        try:
            got = complete(c, prompt)
        except Denied as e:
            # A provider's error text may repeat the prompt, so only our own route refusal is kept whole.
            reason = str(e) if str(e).startswith("answer came from") else str(e).split(":")[0]
            self.caps.registry.audit(scope, "delegate-failed", {**sent, "reason": reason[:100]})
            raise
        self.caps.registry.audit(scope, "delegate", {**sent, "routed_via": got["routed_via"], "usage": got.get("usage")})
        return {**got, "id": sent["id"]}

    def rate(self, send_id, verdict):
        """What became of an answer. Without it a call shows that a model replied, not that work was saved."""
        if verdict not in VERDICTS:
            raise Denied(f"say what became of the answer: {', '.join(VERDICTS)}")
        if not any(d.get("id") == send_id for a, d in self._log() if a == "delegate"):
            raise Denied("no answered call with that id")
        self.caps.registry.audit(self.caps.scope, "delegate-rated", {"id": send_id, "verdict": verdict})

    def report(self):
        """Totals from the receipts. Tokens are what free models spent, not what the native model saved."""
        rows, providers, rated = self._log(), {}, {}
        for action, d in rows:
            if action == "delegate":
                p = providers.setdefault(d["routed_via"].split("/", 1)[0], {"answered": 0, "tokens": 0})
                p["answered"] += 1
                p["tokens"] += (d.get("usage") or {}).get("total_tokens") or 0
            elif action == "delegate-rated":
                rated[d["id"]] = d["verdict"]        # the latest rating of an answer counts
        return {"sent": sum(a == "delegate-send" for a, _ in rows), "failed": sum(a == "delegate-failed" for a, _ in rows),
                "providers": providers, "rated": {v: list(rated.values()).count(v) for v in VERDICTS}}

    def _log(self):
        with self.caps.registry.tx() as t:
            return [(a, json.loads(d)) for a, d in t.execute(
                "SELECT action,detail FROM audit WHERE project=? AND action LIKE 'delegate%' ORDER BY seq", (self.caps.scope.project,))]


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("action", choices=["admit", "ask", "rate", "report"])
    a.add_argument("prompt", nargs="?", help="ask: '-' or nothing reads standard input; rate: the id of the call")
    a.add_argument("verdict", nargs="?", choices=VERDICTS, help="rate only")
    a.add_argument("--shareable", "--public", action="store_true",
                   help="declare the text public or JARVIS source or technical context, with no secrets or personal or trading material")
    a.add_argument("--reenable", action="store_true", help="owner only: admit again after a disable")
    a.add_argument("--state", default=str(ROOT / ".state"))
    a = a.parse_args()
    # Windows pipes default to a local code page. Undecodable input reaches the screen, which refuses it.
    sys.stdin.reconfigure(encoding="utf-8", errors="surrogateescape")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        d = Delegate(a.state)
        if a.action == "admit":
            print(json.dumps(d.admit(a.reenable)))
        elif a.action == "report":
            print(json.dumps(d.report(), indent=1))
        elif a.action == "rate":
            d.rate(a.prompt, a.verdict)
        else:
            prompt = sys.stdin.read() if a.prompt in (None, "-") else a.prompt
            got = d.ask(prompt, a.shareable)
            print(got["answer"])
            print(f"[untrusted answer from {got['routed_via']}; id {got['id']}]", file=sys.stderr)
    except Denied as e:
        sys.exit(f"refused: {e}")


if __name__ == "__main__":
    main()
