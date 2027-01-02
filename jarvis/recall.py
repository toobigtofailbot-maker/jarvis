"""Memory for a person or any model with a shell: python -m jarvis.recall search "why is codex both maker and checker"

Start with `search`, which prints one line per record, then `show` the few you need. The credential decides what you see:
--as operator-a (the default) for one project, --as owner for personal and shared records.
"""
import argparse, json, os, pathlib, shutil, subprocess, sys

from .clean import clean
from .client import Client, GatewayError
from .memory import dump, line

ROOT = pathlib.Path(__file__).resolve().parent.parent


def catalog(rows):
    return "\n".join(f"{r['id']} r{r['revision']} {r['kind']}/{r['status']} ~{r['tokens']} tokens: {clean(r['title'])}" for r in rows) or "Nothing known about that."


def export(call, to):
    """A readable copy as an ICM workspace. Never inside a Git checkout, where it could be published."""
    to = pathlib.Path(to).resolve()
    if to.exists():
        sys.exit(f"{to} already exists")
    at = next(p for p in to.parents if p.exists())
    for parent in to.parents:
        try:
            (parent / ".git").lstat()
        except FileNotFoundError:
            continue
        sys.exit(f"{to} is inside a Git repository; choose a folder outside it")
    inside = subprocess.run(["git", "-C", str(at), "rev-parse", "--git-dir"], capture_output=True, env={**os.environ, "LC_ALL": "C"})
    if inside.returncode == 0:
        sys.exit(f"{to} is inside a Git repository; choose a folder outside it")
    if inside.returncode != 128 or not inside.stderr.startswith(b"fatal: not a git repository ("):
        sys.exit(f"could not rule out a Git repository at {at}")
    shutil.copytree(ROOT / "context/_templates/memory", to)
    (to / "_tools").mkdir()
    shutil.copy(ROOT / "_tools/links.py", to / "_tools")
    rows = [call(f"memory/{r['id']}") for r in call("memory")["records"]]
    for shelf in sorted({(r["kind"], r["project"]) for r in rows}):
        kind, project = shelf
        d = to / kind if kind in ("personal", "shared") else to / "projects" / project / kind
        d.mkdir(parents=True, exist_ok=True)
        mine = [r for r in rows if (r["kind"], r["project"]) == shelf]
        for r in mine:
            (d / f"{r['id']}.md").write_text(dump(r), encoding="utf-8", newline="\n")
        index = [f"- [{clean(r['title']).replace('[', '(').replace(']', ')')}]({r['id']}.md) - {r['status']}, ~{line(r)['tokens']} tokens" for r in mine]
        (d / "_index.md").write_text("\n".join([f"# {kind} - {len(mine)} records, generated", "", *index]) + "\n", encoding="utf-8", newline="\n")
    return f"{len(rows)} records in {to}"


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--url", default="http://127.0.0.1:8787")
    a.add_argument("--state", type=pathlib.Path, default=ROOT / ".state")
    a.add_argument("--as", dest="who", default="operator-a")
    s = a.add_subparsers(dest="do", required=True)
    s.add_parser("list"), s.add_parser("similar")
    p = s.add_parser("search")
    p.add_argument("query")
    p.add_argument("--kind", action="append")
    p.add_argument("--limit", type=int, default=5)
    s.add_parser("show").add_argument("id", nargs="+")
    s.add_parser("export").add_argument("folder")
    p = s.add_parser("add")
    p.add_argument("kind")
    p.add_argument("title")
    p.add_argument("--body", default="")
    p.add_argument("--tag", action="append", default=[])
    p.add_argument("--source", required=True, help="what it rests on: a commit, a file, a decision and its date")
    p.add_argument("--open", action="store_true", help="workers may read it, so it can end up in public")
    for name in ("correct", "verify", "delete", "merge", "share"):
        p = s.add_parser(name)
        p.add_argument("id")
        p.add_argument("--reason", required=True)
        if name in ("correct", "share"):
            p.add_argument("--title", required=name == "correct")
            p.add_argument("--body")
        if name == "correct":
            p.add_argument("--revision", type=int, required=True)
        if name == "merge":
            p.add_argument("--into", required=True)
        if name == "share":
            p.add_argument("--project", action="append", required=True)
    a = a.parse_args(argv)
    sys.stdout.reconfigure(errors="replace")
    try:
        call = Client(a.url, (a.state / "tokens" / a.who).read_text(encoding="ascii").strip()).call
        if a.do == "list":
            got = call("memory")
            print(catalog(got["records"]), *(f"unreadable: {d}" for d in got["damaged"]), sep="\n")
        elif a.do == "similar":
            print(json.dumps(call("memory/similar")["pairs"], indent=1))
        elif a.do == "search":
            print(catalog(map(line, call("memory/search", {"query": a.query, "limit": a.limit, "budget": 8000, **({"kinds": a.kind} if a.kind else {})})["records"])))
        elif a.do == "show":
            print("\n".join(dump(call(f"memory/{i}")) for i in a.id))
        elif a.do == "export":
            print(export(call, a.folder))
        elif a.do == "add":
            r = call("memory", {"kind": a.kind, "title": a.title, "body": a.body, "tags": a.tag, "source": a.source, "tier": "open" if a.open else "private"})
            print(catalog([line(r)]))
        else:
            extra = {"correct": ("title", "body", "revision"), "merge": ("into",), "share": ("title", "body")}.get(a.do, ())
            body = {k: getattr(a, k) for k in extra if getattr(a, k) is not None} | {"reason": a.reason}
            if a.do == "share":
                body["projects"] = a.project
            r = call(f"memory/{a.id}/{a.do}", body)
            print(f"{r['id']}: {r['status']}", *(f"also erased: {i}" for i in r.get("erased", []) if i != r["id"]), sep="\n")
    except (OSError, GatewayError) as e:
        sys.exit(f"{type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
