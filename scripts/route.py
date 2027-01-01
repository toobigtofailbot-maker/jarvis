"""Pick the skills a development task needs, say what really ran, and notice new ones.

python scripts/route.py "task text"        the bundle for this task; --record keeps it in runs/routing.jsonl
python scripts/route.py --usage            what local Claude Code and Codex logs of this project show was opened or called
python scripts/route.py --discover         installed skills the registry does not know; --upstream also checks pinned sources
python scripts/route.py --hook             Claude Code UserPromptSubmit hook: reads the prompt from stdin

This routes owner-directed development sessions. Workers get their skills from jarvis/skills.py.
A route is advice and a log line is evidence of use. Neither grants any permission.
"""
import datetime, itertools, json, os, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAP = ROOT / "config/routing.json"
MANIFEST = ROOT / "config/engineering_capabilities.json"
HOME = pathlib.Path.home()
SKILL_DIRS = (HOME / ".claude/skills", HOME / ".codex/skills", HOME / ".agents/skills",
              ROOT / ".claude/skills", ROOT / ".agents/skills")
OPENED = re.compile(r"skills[\\/]+([a-z0-9][a-z0-9_-]*)[\\/]+SKILL\.md", re.I)
# One command that prints files, up to where the next command starts.
READS = re.compile(r"\b(?:cat|sed -n|head|tail|nl|rg|type|Get-Content)\b[^;&|\n]*")     # case matters: git's HEAD is not `head`
# Where this project's sessions run: the owner keeps every checkout in one JARVIS folder.
WORKSPACE = ROOT.parent if ROOT.parent.name.lower() == "jarvis" else ROOT


def load(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def installed(host=None):
    """Skill names on this machine, for one host (`claude` or `codex`) or for all."""
    skip = {"claude": ".codex", "codex": ".claude"}.get(host)
    dirs = [d for d in SKILL_DIRS if not (skip and d.parent.name in (skip, ".agents" if host == "claude" else skip))]
    names = {p.parent.name for d in dirs for p in d.glob("*/SKILL.md")}
    # Plugins and Codex's own system skills sit deeper.
    for h, folder in (("claude", ".claude/plugins/cache"), ("codex", ".codex/plugins/cache"), ("codex", ".codex/skills/.system")):
        if host in (None, h):
            for p in (HOME / folder).rglob("SKILL.md"):     # a one-skill plugin keeps it in its version folder
                versioned = re.fullmatch(r"[0-9][0-9.]*", p.parent.name)
                names.add(p.parent.parent.name if versioned else p.parent.name)
    return names


def this_host():
    return "claude" if os.environ.get("CLAUDECODE") else "codex"


def route(text, table, have, host="claude"):
    """Stages that fit the text, then their skills in order. `missing` is mandatory and not on this host."""
    stages = [s for s in table["stages"] if not s.get("match") or re.search(s["match"], text, re.I)]
    use, optional, missing = [], [], []
    built_in = table["built_in"].get(host, [])
    for stage in stages:
        for name in stage["use"]:
            if name in use or name in missing:
                continue
            (use if name in have or name in built_in else missing).append(name)
        optional += [n for n, why in stage.get("also", {}).items() if n in have and re.search(why, text, re.I)]
    return {"stages": [s["id"] for s in stages], "use": use,
            "optional": [n for n in dict.fromkeys(optional) if n not in use], "missing": missing}


def brief(r, table):
    lines = [f"Skill route ({', '.join(r['stages'])}): load {', '.join(r['use'])}."]
    if r["optional"]:
        lines.append(f"Also fits: {', '.join(r['optional'])}.")
    if r["missing"]:
        lines.append("Not on this host, use the equivalent and say so: "
                     + ", ".join(f"{n} -> {table['equivalents'].get(n, 'none recorded')}" for n in r["missing"]) + ".")
    return "\n".join(lines + ["Read only what you need. Before finishing, say which you actually used."])


def unknown(have, manifest):
    return sorted(have - {c["name"] for c in manifest["capabilities"]})


def _json_lines(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                yield json.loads(line)
            except ValueError:
                continue


def _calls(event):
    """(name, arguments) for every tool call in one Claude Code or Codex log line. Tool output is ignored."""
    message = event.get("message")
    if event.get("type") == "assistant" and isinstance(message, dict):
        for c in message.get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                yield c.get("name", ""), c.get("input") or {}
    p = event.get("payload")
    if event.get("type") == "response_item" and isinstance(p, dict) and p.get("type", "").endswith("_call"):
        yield p.get("name", ""), p.get("arguments") or p.get("input") or ""
    if event.get("type") == "event_msg" and isinstance(p, dict):
        item = p.get("item") or {}
        if item.get("type") in ("mcp_tool_call", "McpToolCall"):
            yield f"mcp__{item.get('server')}__{item.get('tool')}", item.get("arguments") or {}
        if p.get("type") == "mcp_tool_call_end":
            i = p.get("invocation") or {}
            yield f"mcp__{i.get('server')}__{i.get('tool')}", i.get("arguments") or {}


def _day(event):
    return str(event.get("timestamp", ""))[:10]


def observed(events, known):
    """(kind, name, day) for each known skill opened and each MCP tool called."""
    found = []
    for e in events:
        for name, args in _calls(e):
            opened = []
            if name == "Skill" and isinstance(args, dict):
                opened = [str(args.get("skill", "")).split(":")[-1]]
            elif name.startswith("mcp__"):
                found.append(("mcp", name[5:], _day(e)))
            elif name not in ("Write", "Edit", "apply_patch"):     # writing about a path is not opening it
                text = args if isinstance(args, str) else json.dumps(args)
                parts = [text] if name == "Read" else READS.findall(text)
                opened = sorted({n for part in parts for n in OPENED.findall(part)})
            found += [("skill", n, _day(e)) for n in opened if n in known]
    return found


def ours(cwd, workspace=WORKSPACE):
    """Only sessions inside this project's folder are read. Other projects stay unread."""
    if not cwd:
        return False
    here, there = (os.path.normcase(os.path.abspath(p)) for p in (cwd, workspace))
    return here == there or here.startswith(there + os.sep)


def _first_folder(path):
    """The first working folder a log names, looking no further than its first 20 lines, readable or not."""
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in itertools.islice(f, 20):
            try:
                event = json.loads(line)
            except ValueError:
                continue
            payload = event.get("payload") if isinstance(event, dict) else None
            cwd = isinstance(event, dict) and (event.get("cwd") or (payload.get("cwd") if isinstance(payload, dict) else None))
            if cwd:
                return cwd
    return None


def logs(home=HOME, workspace=WORKSPACE):
    """A log's first lines say where it ran; the rest is read only when that is inside this project.

    Folder names cannot decide it: Claude Code writes a sibling `jarvis-notes` like a subfolder `jarvis/notes`.
    """
    for host, pattern in (("claude-code", ".claude/projects/**/*.jsonl"), ("codex", ".codex/sessions/**/*.jsonl")):
        for path in home.glob(pattern):
            if ours(_first_folder(path), workspace):
                yield host, path


def inside(events, workspace=WORKSPACE):
    """Events while the session was in the project. A session that moves elsewhere stops counting."""
    here = False
    for e in events:
        if not isinstance(e, dict):
            continue
        payload = e.get("payload")
        cwd = e.get("cwd") or (payload.get("cwd") if isinstance(payload, dict) else None)
        if cwd:
            here = ours(cwd, workspace)
        if here:
            yield e


def usage(paths, known):
    rows, sessions = {}, {}
    for host, path in paths:
        sessions[host] = sessions.get(host, 0) + 1
        for kind, name, day in observed(inside(_json_lines(path)), known):
            r = rows.setdefault((host, kind, name), {"host": host, "kind": kind, "name": name, "times": 0, "logs": set(), "last": day})
            r["times"] += 1
            r["logs"].add(path)
            r["last"] = max(r["last"], day)
    return {"sessions": sessions, "seen": [{**r, "logs": len(r["logs"])} for _, r in sorted(rows.items())]}


def upstream(manifest):
    """Pinned GitHub sources whose default branch has moved. A move is a reason to look, never to update."""
    pins = {}
    for c in manifest["capabilities"]:
        source, revision = str(c.get("source", "")), str(c.get("revision", ""))[:40]
        if re.fullmatch(r"[\w-]+/[\w.-]+", source):
            source = "https://github.com/" + source
        if re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+", source) and re.fullmatch(r"[0-9a-f]{40}", revision):
            pins.setdefault(source, {})[c["name"]] = revision
    for source, names in sorted(pins.items()):
        try:
            out = subprocess.run(["git", "ls-remote", source, "HEAD"], capture_output=True, text=True, timeout=30).stdout.split()
        except subprocess.TimeoutExpired:
            out = []
        head = out[0] if out else None
        yield {"source": source, "skills": sorted(names), "head": head,
               "state": "unreachable" if not head else "same" if set(names.values()) == {head} else
                       "partly" if head in names.values() else "moved"}


def main(argv):
    table, manifest = load(MAP), load(MANIFEST)
    if "--usage" in argv:
        print(json.dumps(usage(logs(), installed() | {c["name"] for c in manifest["capabilities"]}), indent=1))
    elif "--discover" in argv:
        print("not in the registry:", ", ".join(unknown(installed(), manifest)) or "none")
        if "--upstream" in argv:
            for row in upstream(manifest):
                print(f"{row['state']:12} {row['source']}  ({len(row['skills'])} skills)")
    elif "--hook" in argv:
        text = (json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")).get("prompt", "")
        have = installed("claude")
        print(brief(route(text, table, have), table))
        new = unknown(have, manifest)
        if new:
            print(f"{len(new)} installed skills are not assessed yet: {', '.join(new[:5])}. "
                  "Assess before relying on them (docs/ADOPT_LOOP_2_1_R.md).")
    else:
        words = [a for a in argv if a != "--record"]
        if not words:
            sys.exit(__doc__)
        result = route(" ".join(words), table, installed(this_host()), this_host())
        print(brief(result, table))
        if "--record" in argv:
            out = ROOT / "runs/routing.jsonl"
            out.parent.mkdir(exist_ok=True)
            head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
            with out.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                                    "head": head, **result}) + "\n")     # the task text is not kept


if __name__ == "__main__":
    main(sys.argv[1:])
