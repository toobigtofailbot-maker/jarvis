"""Send a small, public task to a free model through a self-hosted FreeLLMAPI router.

admit -> (every call) registry status, pinned config, data screen, provider preflight -> answer -> receipt.

Speaks only the router's own MCP endpoint, on loopback. The router holds the provider keys; this holds
none of them. What it returns is untrusted text: advice for a session, never evidence or a verdict.
"""
import argparse, hashlib, http.client, json, os, re, sys, urllib.error, urllib.parse, urllib.request

from .capability import ROOT, Capabilities, Denied, outside_scope
from .control import digest

CONFIG = ROOT / "config/freellmapi.json"
LOOPBACK = ("127.0.0.1", "localhost", "::1")

# A backstop for mistakes, not proof that text is public: the caller's declaration is the first control.
SENSITIVE = [(name, re.compile(pattern)) for name, pattern in (
    ("private key", r"-----BEGIN [A-Z ]*PRIVATE KEY( BLOCK)?-----"),
    ("access token", r"\b(sk-|gsk_|ghp_|gho_|github_pat_|freellmapi-|AKIA|AIza|xox[abp]-)[A-Za-z0-9_\-]{12,}|\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}"),
    ("authorization header", r"(?i)\bauthorization\s*:\s*\S+|\bbearer\s+[A-Za-z0-9._+/=\-]{16,}"),
    ("secret assignment", r"(?i)(password|passwd|secret|api[_-]?key|token|(access|encryption|private)[_-]?key)[A-Za-z0-9_]*[\"']?\s*[=:]\s*[\"']?[^\s\"']{8,}"),
    ("password in a URL", r"(?i)\b[a-z][a-z0-9+.\-]*://[^/\s:@]+:[^/\s@]+@"),
    ("long opaque string", r"\b(?=[A-Za-z0-9_\-]*\d)(?=[A-Za-z0-9_\-]*[A-Za-z])[A-Za-z0-9_\-]{32,}"),
    ("email address", r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"),
    ("user home path", r"(?i)([a-z]:\\users\\|/home/|/users/|/root/)[A-Za-z0-9._\-]+"),
)]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def mcp(tool, arguments, timeout=150):
    """One tools/call on the router. Never proxied and never redirected: the prompt stays on this host."""
    url = os.environ.get("FREELLMAPI_URL", "http://127.0.0.1:3001").rstrip("/")
    key = os.environ.get("FREELLMAPI_KEY", "")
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
    return sorted(have)


def screen(prompt, limit):
    if not prompt.strip() or len(prompt) > limit:
        raise Denied(f"prompt must hold 1 to {limit} characters")
    try:
        prompt.encode()
    except UnicodeError:
        raise Denied("prompt is not valid text") from None
    found = [name for name, pattern in SENSITIVE if pattern.search(prompt)]
    if found:
        raise Denied(f"looks confidential: {', '.join(found)}")


def complete(c, prompt):
    got = mcp("ask_freellmapi", {"prompt": prompt, "max_tokens": 2048})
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
        with registry.tx() as t:
            disabled = t.execute("SELECT 1 FROM capabilities WHERE project=? AND id=? AND status='disabled'",
                                 (scope.project, c["id"])).fetchone()
        if disabled and not reenable:
            raise Denied("disabled by an operator; only the owner re-enables it, with admit --reenable")
        providers = preflight(c)
        probe = complete(c, "Reply with the single word: ready")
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

    def ask(self, prompt, public=False):
        c, scope = config(), self.caps.scope
        if not public:
            raise Denied("only work declared public may leave this host")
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
        # Recorded before the send: an outcome nobody saw must still show that text left.
        sent = {"version": c["version"], "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "chars": len(prompt)}
        self.caps.registry.audit(scope, "delegate-send", sent)
        try:
            got = complete(c, prompt)
        except Denied as e:
            self.caps.registry.audit(scope, "delegate-failed", {**sent, "reason": str(e)[:300]})
            raise
        self.caps.registry.audit(scope, "delegate", {**sent, "routed_via": got["routed_via"], "usage": got.get("usage")})
        return got


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("action", choices=["admit", "ask"])
    a.add_argument("prompt", nargs="?", help="'-' or nothing reads standard input")
    a.add_argument("--public", action="store_true", help="declare that the prompt holds nothing confidential")
    a.add_argument("--reenable", action="store_true", help="owner only: admit again after a disable")
    a.add_argument("--state", default=str(ROOT / ".state"))
    a = a.parse_args()
    try:
        d = Delegate(a.state)
        if a.action == "admit":
            print(json.dumps(d.admit(a.reenable)))
        else:
            prompt = sys.stdin.read() if a.prompt in (None, "-") else a.prompt
            got = d.ask(prompt, a.public)
            print(got["answer"])
            print(f"[untrusted answer from {got['routed_via']}]", file=sys.stderr)
    except Denied as e:
        sys.exit(f"refused: {e}")


if __name__ == "__main__":
    main()
