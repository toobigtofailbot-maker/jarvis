"""Build, start, stop or re-key the local guarded runtime. State lives in .state/, never in Git."""
import argparse, hashlib, json, os, pathlib, secrets, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TAG = os.environ.get("JARVIS_TAG", "dev")       # another tag lets a branch be built and tested beside the live runtime
PROJECTS = json.loads((ROOT / "config/projects.json").read_text(encoding="utf-8"))
# One identity per role and project, and one for the owner, who alone reads personal memory and releases records between projects.
PRINCIPALS = [(f"{role}-{p['key']}", name, role) for name, p in PROJECTS.items() for role in ("ingress", "maker", "checker", "operator")] + [
    ("owner", "owner", "owner")]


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


# Ledger first: a later Hermes copy can only be ahead of it, which start-up reconciliation repairs.
BACKUP = """
import io, pathlib, sqlite3, sys, tarfile, tempfile
state = pathlib.Path('/state')
files = [state / 'control.sqlite', *sorted((state / 'hermes').rglob('*.db')), *sorted((state / 'hermes').rglob('board.json')), 
         # Everything memory holds, the markers of deleted words and a half-done erasure too, but no half-written file.
         *sorted(f for f in (state / 'memory').rglob('*') if f.is_file() and f.suffix != '.tmp')]
with tarfile.open(fileobj=sys.stdout.buffer, mode='w|gz') as tar, tempfile.TemporaryDirectory() as tmp:
    for f in files:
        copy = f
        if f.suffix in ('.sqlite', '.db'):
            copy = pathlib.Path(tmp) / 'copy'
            copy.unlink(missing_ok=True)
            src, dst = sqlite3.connect(f), sqlite3.connect(copy)
            src.backup(dst)
            assert dst.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
            src.close(), dst.close()
        tar.add(copy, f.relative_to(state).as_posix())
"""
RESTORE = """
import pathlib, sys, tarfile
state = pathlib.Path('/state')
if any(state.iterdir()):
    sys.exit('refusing to restore over existing state')
with tarfile.open(fileobj=sys.stdin.buffer, mode='r|gz') as tar:
    tar.extractall(state, filter='data')
"""


def backup(state, path, **opts):
    """Online backup. The archive holds task content, so it is created readable by the owner only."""
    with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
        compose(state, "exec", "-T", "gateway", "python", "-c", BACKUP, stdout=f, **opts)


def restore(state, path, **opts):
    """Into an empty stack only."""
    keys(state)
    with open(path, "rb") as f:
        compose(state, "run", "--rm", "-T", "--no-deps", "gateway", "python", "-c", RESTORE, stdin=f, **opts)


def build():
    jobs = [subprocess.Popen(["docker", "build", "-q", "-f", str(ROOT / f"infra/{d}/Dockerfile"), "-t", f"jarvis-{t}:{TAG}", str(ROOT)])
            for d, t in (("hermes", "hermes"), ("verifier", "sandbox"))]
    if any([j.wait() for j in jobs]):
        sys.exit("image build failed")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("action", choices=["build", "up", "down", "rotate", "backup", "restore"])
    a.add_argument("names", nargs="*", help="principals to rotate (maker-a), or the backup file")
    a.add_argument("--state", type=pathlib.Path, default=ROOT / ".state")
    a.add_argument("--stack", default="jarvis")
    a.add_argument("--port", type=int, default=8787)
    a = a.parse_args()
    state, opts = a.state.resolve(), {"stack": a.stack, "port": a.port}
    if a.action == "build":
        return build()
    if a.action in ("backup", "restore"):
        if len(a.names) != 1:
            sys.exit(f"{a.action} needs one file")
        return {"backup": backup, "restore": restore}[a.action](state, a.names[0], **opts)
    unknown = set(a.names) - {p[0] for p in PRINCIPALS}
    if unknown or (a.action == "rotate") != bool(a.names):
        sys.exit("rotate needs principal names from: " + ", ".join(p[0] for p in PRINCIPALS))
    if a.action == "down":              # volumes are kept: they hold Hermes state
        return compose(state, "down", **opts)
    keys(state, a.names)
    compose(state, "up", "-d", "--wait", *(["--force-recreate"] if a.names else []), **opts)


if __name__ == "__main__":
    main()
