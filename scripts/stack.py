"""Build, start, stop or re-key the local guarded runtime. State lives in .state/, never in Git."""
import argparse, hashlib, json, os, pathlib, secrets, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PRINCIPALS = [(f"{role}-{p}", project, role) for p, project in (("a", "jarvis"), ("b", "sandbox"))
              for role in ("ingress", "maker", "checker", "operator")]


def keys(state, rotate=()):
    """Create missing tokens, replace the named ones. The gateway only ever sees digests."""
    tokens = state / "tokens"
    tokens.mkdir(parents=True, exist_ok=True, mode=0o700)
    rows = []
    for name, project, role in PRINCIPALS:
        f = tokens / name
        if name in rotate or not f.exists():
            f.write_text(secrets.token_urlsafe(32), encoding="ascii")
        rows.append({"name": name, "project": project, "role": role,
                     "token_sha256": hashlib.sha256(f.read_bytes()).hexdigest()})
    (state / "principals.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


def compose(state, *args, stack="jarvis", port=8787, **kw):
    env = {**os.environ, "JARVIS_STATE": state.as_posix(), "JARVIS_STACK": stack, "JARVIS_PORT": str(port)}
    return subprocess.run(["docker", "compose", "-f", str(ROOT / "infra/compose.yaml"), *args], env=env, check=True, **kw)


def build():
    jobs = [subprocess.Popen(["docker", "build", "-q", "-f", str(ROOT / f"infra/{d}/Dockerfile"), "-t", f"jarvis-{t}:dev", str(ROOT)])
            for d, t in (("hermes", "hermes"), ("verifier", "sandbox"))]
    if any([j.wait() for j in jobs]):
        sys.exit("image build failed")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("action", choices=["build", "up", "down", "rotate"])
    a.add_argument("names", nargs="*", help="principals to rotate, e.g. maker-a")
    a.add_argument("--state", type=pathlib.Path, default=ROOT / ".state")
    a.add_argument("--stack", default="jarvis")
    a.add_argument("--port", type=int, default=8787)
    a = a.parse_args()
    state, opts = a.state.resolve(), {"stack": a.stack, "port": a.port}
    if a.action == "build":
        return build()
    unknown = set(a.names) - {p[0] for p in PRINCIPALS}
    if unknown or (a.action == "rotate") != bool(a.names):
        sys.exit("rotate needs principal names from: " + ", ".join(p[0] for p in PRINCIPALS))
    if a.action == "down":              # volumes are kept: they hold Hermes state
        return compose(state, "down", **opts)
    keys(state, a.names)
    compose(state, "up", "-d", "--wait", *(["--force-recreate"] if a.names else []), **opts)


if __name__ == "__main__":
    main()
