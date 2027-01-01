"""Pick the skills a development task needs, say what really ran, and notice new ones.

python scripts/route.py "task text"        the bundle for this task; --record keeps it in runs/routing.jsonl
python scripts/route.py --where "task text" [--data code|private] [--shareable] [--conserve] [--without cloud,local,codex,freellmapi]
                                          where to run it, why, and what to fall back to. It starts nothing.
python scripts/route.py --receipt "task text" --events FILE...
                                          a cloud session runs no hooks: check saved list_events pages of it for the
                                          skills its route requires. Exits 1 unless all were opened.
python scripts/route.py --usage            what local Claude Code and Codex logs of this project show was opened or called
python scripts/route.py --discover         installed skills the registry does not know; --upstream also checks pinned sources
python scripts/route.py --hook             UserPromptSubmit hook (Claude Code and Codex): routes the prompt, and asks a
                                          few pinned sources a week whether they moved (SKILL_UPSTREAM=off: none)
python scripts/route.py --stop             Stop hook: a session that changed files must open what its route requires,
                                          unless your own prompt set it aside. A "skipped <name>: <why>"
                                          line records why; the skill stays owed. Sent back twice, then recorded as unmet.

This routes owner-directed development sessions. Workers get their skills from jarvis/skills.py.
A route grants no permission. Workers run with hooks off, so nothing here covers them.
"""
import argparse, concurrent.futures, datetime, itertools, json, os, pathlib, re, signal, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAP = ROOT / "config/routing.json"
MANIFEST = ROOT / "config/engineering_capabilities.json"
STATE = ROOT / "runs/routing"               # one file per session, ignored by Git
CHECKS = ROOT / "runs/upstream.json"        # when each pinned source was last asked, and what it said
CHECK_AGE, RETRY_AGE = 7 * 86400, 86400     # a source is asked weekly, an unreachable one again after a day
GIT = ["git"]
CHECK_AT_ONCE, CHECK_SECONDS = 3, 5         # well inside the hook's own time limit
EDITS = ("Edit", "Write", "NotebookEdit", "apply_patch")
BLOCKS = 2
# Only a paragraph that is the instruction and nothing else, the first or last of the prompt, sets a required skill
# aside. A miss only means the session is sent back; a wrong match would switch enforcement off, so nothing looser counts.
SKILL = r"(?:the )?[a-z0-9][a-z0-9-]*(?: skill)?"
ASIDE = re.compile(r"(?:please,? |(?P<ask>can you |could you ))?(?:"
                   r"(?P<all>(?:open |load |use )?no skills|skip (?:all )?(?:the |your )?skills"
                   r"|(?:do not|don't) (?:open|load|use) (?:any )?skills?(?: here)?)"
                   rf"|(?:skip|(?:do not|don't) (?:open|load|use)) (?P<names>{SKILL}(?:(?:, and |, | and ){SKILL})*))"
                   r"(?:,? please| for this(?: one| task| change)?| this time)*(?(ask)[.!?]?|[.!]?)", re.I)
# Context7 as a configured server, or as a claude.ai connector, which logs an opaque id for a name.
CONTEXT7 = re.compile(r"(?:(?:plugin_context7_)?context7[\w-]*?|[0-9a-f]{8}-[0-9a-f-]{27})__query-docs", re.I)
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
    names |= {n for n, (_, h, _) in bundled().items() if host in (None, h.split("-")[0])}
    return names


def bundled(home=HOME):
    """Skills that plugins and Codex itself ship, deeper than the skill folders: name -> (plugin, host, folder)."""
    found = {}
    for host, folder in (("claude-code", ".claude/plugins/cache"), ("codex", ".codex/plugins/cache"), ("codex", ".codex/skills/.system")):
        for p in sorted((home / folder).rglob("SKILL.md")):
            versioned = re.fullmatch(r"[0-9][0-9.]*", p.parent.name)      # a one-skill plugin keeps it in its version folder
            plugin = "/".join(p.relative_to(home / folder).parts[:2]) if folder.endswith("cache") else "codex-system"
            found[p.parent.parent.name if versioned else p.parent.name] = (plugin, host, p.parent)
    return found


def this_host():
    return "claude" if os.environ.get("CLAUDECODE") else "codex"


MIN_RUNS = 10       # per arm; fewer is an anecdote, and small tasks say little about real ones


def _verdict(row):
    """"helps", "no gain" or "unclear" for one matched measurement with and without a capability; None if it cannot count."""
    try:
        a, b = row["with"], row["without"]
        if row["size"] not in ("medium", "complex") or min(a["runs"], b["runs"]) < MIN_RUNS:
            return None
        gain = a["accepted"] / a["runs"] - b["accepted"] / b["runs"]
        costs = [(a[k], b[k]) for k in ("tokens", "seconds", "rework")]      # means per run
        if gain >= 0.1:
            return "helps"
        if gain <= 0 and all(x >= y for x, y in costs) and any(x > y for x, y in costs):
            return "no gain"
        return "unclear"                                    # a real sample that disagrees is a reason to keep offering
    except (KeyError, TypeError, ArithmeticError):      # a bad row must not cost the person their prompt
        return None


def no_gain(manifest):
    """Capabilities every counted measurement found no use for. One that disagrees, or none, changes nothing."""
    found = set()
    for c in manifest["capabilities"]:
        rows = c.get("results")
        verdicts = {v for v in map(_verdict, rows if isinstance(rows, list) else []) if v}
        if verdicts == {"no gain"}:
            found.add(c["name"])
    return found


def route(text, table, have, host="claude", unhelpful=()):
    """Stages that fit the text, then their skills in order. `missing` is mandatory and not on this host.

    Only `required` is a gate. The rest is offered, and a measured lack of gain withdraws the offer.
    """
    stages = [s for s in table["stages"] if not s.get("match") or re.search(s["match"], text, re.I)]
    use, optional, missing = [], [], []
    required = [n for s in stages for n in s.get("require", [])]
    built_in = table["built_in"].get(host, [])
    for stage in stages:
        for name in stage["use"]:
            if name in use or name in missing:
                continue
            (use if name in have or name in built_in else missing).append(name)
        optional += [n for n, why in stage.get("also", {}).items() if n in have and re.search(why, text, re.I)]
    dropped = [n for n in dict.fromkeys(use + optional) if n in unhelpful and n not in required and n not in table.get("gates", [])]
    use = [n for n in use if n not in dropped]
    return {"stages": [s["id"] for s in stages], "use": use, "dropped": dropped,
            "optional": [n for n in dict.fromkeys(optional) if n not in use and n not in dropped], "missing": missing,
            "required": [n for n in dict.fromkeys(required) if n in use]}


def waived(text, required):
    """The required skills this prompt sets aside: "*" for all of them, else the ones it names."""
    text = re.sub(r"(?s)```.*?(?:```|$)", "code", text.replace("\u2019", "'").replace("\r\n", "\n"))
    paragraphs = [x for x in re.split(r"\n[ \t]*\n", text) if x.strip()]
    names = set()
    for paragraph in paragraphs[:1] + paragraphs[-1:]:
        # An indented block is code, and what follows a colon is what is being talked about.
        before = paragraphs[-2].rstrip() if len(paragraphs) > 1 and paragraph is paragraphs[-1] else ""
        if paragraph.startswith(("    ", "\t")) or before.endswith(":"):
            continue
        match = ASIDE.fullmatch(paragraph.strip())
        if not match:
            continue
        if match["all"]:
            return ["*"]
        named = re.split(r", and |, | and ", match["names"].lower())
        names |= {n.removeprefix("the ").removesuffix(" skill") for n in named}
    return [n for n in required if n in names]


def brief(r, table):
    lines = [f"Skill route ({', '.join(r['stages'])})."]
    offered = [n for n in r["use"] + r["optional"] if n not in r["required"]]
    if offered:
        lines.append(f"Load only what is likely to help here: {', '.join(offered)}.")
    if r.get("dropped"):
        lines.append(f"Measured with no gain, so not offered: {', '.join(r['dropped'])}.")
    if r["missing"]:
        lines.append("Not on this host, use the equivalent and say so: "
                     + ", ".join(f"{n} -> {table['equivalents'].get(n, 'none recorded')}" for n in r["missing"]) + ".")
    if r["required"]:
        lines.append(f"Required if you change files: {', '.join(r['required'])}. Open each; a skip line does not replace one.")
    return "\n".join(lines + ["Read only what you need. Before finishing, say which you actually used."])


def where(text, rules, data=None, shareable=False, without=()):
    """The first place that may run a task, then what to fall back to. Privacy and capability come before cost.

    A fallback is only ever a later entry of the same list, so what is kept off a place stays off it. Nothing leaves
    the workstation unless the caller declares `data="code"`: word patterns cannot recognise every private task.
    """
    sys.path.insert(0, str(ROOT))
    from jarvis.delegate import SENSITIVE       # the same screen that guards what is sent to a free model
    marked = bool(re.search(rules["private"], text.replace("\u2019", "'"), re.I))
    plain = re.sub(r"\b[0-9a-f]{40}\b", "commit", text)      # a review names the commit it judges
    if data == "private" or (marked and data != "code") or any(p.search(plain) for _, p in SENSITIVE):
        kind = "private"
    elif re.search(rules["disabled"], text, re.I):
        kind = "disabled"
    elif re.search(rules["workstation"], text, re.I):
        kind = "workstation"
    elif data != "code":
        kind = "undeclared"
    elif shareable and not marked and re.search(rules["draft"], text, re.I) and not re.search(rules["judgement"], text, re.I):
        kind = "draft"
    else:
        kind = "review" if re.search(rules["judgement"], text, re.I) else "build"
    off = set(without)
    if data != "code":
        off.add("codex")                        # Codex sends what it reads to its provider
    if "local" in off:                          # the workstation is away, and with it everything that runs there
        off |= {"codex", "freellmapi"}
    places = [p for p in rules["kinds"][kind]["places"] if p not in off]
    return {"kind": kind, "place": places[0] if places else "wait", "fallback": places[1:], "why": rules["kinds"][kind]["why"]}


def allowance(setting, conserve=False, now=None):
    """How hard to use the plan. The allowance is one for all the owner's projects, and nothing here can read it:
    someone sets `mode` to conserve when the credit runs low. Only the promotion's end date is known in advance."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    over = now >= datetime.datetime.fromisoformat(setting["promo_ends"])
    mode = "conserve" if conserve or over or setting["mode"] != "promo" else "promo"
    return {"allowance": mode, "parallel": setting["parallel"][mode]}


def session_events(paths):
    """The calls in saved `list_events` pages of a cloud session, shaped like local log lines."""
    for path in paths:
        page = load(path)
        for e in (page.get("ccr") or page)["data"]:
            body = e.get("assistant")
            if isinstance(body, dict):
                body = body.get("internal_anthropic_catchall", body)
                yield {"type": "assistant", "message": body.get("message")}


def receipt(text, table, events, root=ROOT):
    """Which required skills a cloud session asked to open, from its own events.

    What it must open is fixed by the repository, not by the machine that checks: its skills and the built-in ones,
    or the recorded equivalent. Only Skill, Read and Context7 calls count; a command or a message naming a skill
    does not. It shows that a call was made, not that it succeeded or was applied.
    """
    have = {p.parent.name for p in (root / ".claude/skills").glob("*/SKILL.md")} | set(table["built_in"]["claude"])
    every = {n for s in table["stages"] for n in s["use"]}
    required, unavailable = [], []
    for name in route(text, table, every)["required"]:
        use = name if name in have else table["equivalents"].get(name)
        (required if use in have else unavailable).append(use if use in have else name)
    events, opened = list(events), set()
    for e in events:
        for name, args in _calls(e):
            args = args if isinstance(args, dict) else {}
            if name == "Skill":
                opened.add(str(args.get("skill", "")).split(":")[-1])
            elif name == "Read":
                opened.update(OPENED.findall(str(args.get("file_path", ""))))
            elif name.startswith("mcp__") and CONTEXT7.fullmatch(name[5:]):
                opened.add("context7")
    required = list(dict.fromkeys(required))
    missing = [n for n in required if n not in opened]
    return {"required": required, "opened": sorted(opened), "missing": missing, "unavailable": unavailable,
            "outcome": "unverifiable" if not events else "unmet" if missing else "met"}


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


def pins(manifest):
    """{GitHub source: {skill name: pinned commit}}."""
    found = {}
    for c in manifest["capabilities"]:
        source, revision = str(c.get("source", "")), str(c.get("revision", ""))[:40]
        if re.fullmatch(r"[\w-]+/[\w.-]+", source):
            source = "https://github.com/" + source
        if re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+", source) and re.fullmatch(r"[0-9a-f]{40}", revision):
            found.setdefault(source, {})[c["name"]] = revision
    return found


def bare_git(home):
    """An environment with none of the person's or the checkout's git settings, tokens or netrc in it."""
    keep = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")
            and k.upper() != "SSH_ASKPASS"                          # git falls back on it for a password
            and not (k.upper().endswith("_PROXY") and "@" in v)}    # a proxy address with a password in it
    return keep | {"HOME": home, "USERPROFILE": home, "XDG_CONFIG_HOME": home, "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CEILING_DIRECTORIES": str(pathlib.Path(home).parent),
                   "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}


def _run_all(command, timeout, **kwargs):
    """subprocess.run, but a timeout ends the helpers the command started too (git's remote-https outlives git)."""
    group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    p = subprocess.Popen(command, **kwargs, **group)
    try:
        p.wait(timeout)
    finally:
        if p.poll() is None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
            else:
                os.killpg(p.pid, signal.SIGKILL)
            p.wait()


def head_of(source, timeout=30):
    """The commit a public repository's default branch is on, or None. Asks for no credential and sends none."""
    tls = ["-c", "http.sslBackend=schannel"] if os.name == "nt" else []     # the system file that says so is not read
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home, tempfile.TemporaryFile() as out:
        try:                            # a pipe would stay open in git's helper process after a timeout
            _run_all([*GIT, "-c", "credential.helper=", "-c", "core.askPass=", *tls, "-c", "http.lowSpeedLimit=1000", "-c",
                            f"http.lowSpeedTime={timeout}", "ls-remote", source, "HEAD"], timeout, cwd=home,
                     stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.DEVNULL, env=bare_git(home))
        except (OSError, subprocess.TimeoutExpired):
            return None
        out.seek(0)
        words = out.read().decode("ascii", "replace").split()
    return words[0] if words and re.fullmatch(r"[0-9a-f]{40}", words[0]) else None


def compare(pinned, head):
    return ("unreachable" if not head else "same" if set(pinned) == {head} else
            "partly" if head in pinned else "moved")


def upstream(manifest):
    """Pinned GitHub sources whose default branch has moved. A move is a reason to look, never to update."""
    for source, names in sorted(pins(manifest).items()):
        head = head_of(source)
        yield {"source": source, "skills": sorted(names), "head": head, "state": compare(names.values(), head)}


def watch(manifest, path=CHECKS, now=None, look=head_of, tell=print):
    """The part of the upstream check that routing runs: the few sources longest unchecked, in a few seconds.

    Tells, and returns, a line for each source found on a commit not reported before. A commit is recorded only after
    it was told, so a hook that is cut off tells it again. It installs and updates nothing.
    One prompt checks at a time; another arriving meanwhile goes without.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_suffix(".lock")
    if lock.exists() and time.time() - lock.stat().st_mtime > 60:      # left by a hook that was cut off
        lock.unlink(missing_ok=True)
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        return []
    try:
        return _check_due(manifest, path, time.time() if now is None else now, look, tell)
    finally:
        lock.unlink(missing_ok=True)


def _replace(path, value):
    """Whole or not at all, so a hook that is cut off does not lose what was already reported."""
    part = path.with_suffix(".part")
    part.write_text(json.dumps(value), encoding="utf-8")
    os.replace(part, path)


def _check_due(manifest, path, now, look, tell):
    try:
        seen = load(path)
        seen = {k: v for k, v in seen.items() if isinstance(v, dict) and isinstance(v.get("at", 0), (int, float))
                and isinstance(v.get("heads", []), list)}
    except (FileNotFoundError, ValueError, AttributeError):     # none yet, or damaged
        seen = {}
    except OSError:                                             # there but unreadable now: leave it be
        return []
    pinned = pins(manifest)
    due = sorted((s for s in pinned if now - seen.get(s, {}).get("at", 0) >= CHECK_AGE),
                 key=lambda s: (seen.get(s, {}).get("at", 0), s))[:CHECK_AT_ONCE]
    if not due:
        return []
    for source in due:      # claimed before asking, so a hook that is cut off does not ask again at every prompt
        seen[source] = seen.get(source, {}) | {"at": now}
    _replace(path, seen)
    with concurrent.futures.ThreadPoolExecutor(len(due)) as pool:
        heads = list(pool.map(lambda s: look(s, CHECK_SECONDS), due))
    lines = []
    for source, head in zip(due, heads, strict=True):
        if not head:
            seen[source]["at"] = now - CHECK_AGE + RETRY_AGE
        elif compare(pinned[source].values(), head) != "same" and head not in seen[source].get("heads", []):
            lines.append(f"Upstream moved: {source.removeprefix('https://github.com/')} ({len(pinned[source])} skills pinned "
                         "here). Nothing was changed. Triage it with docs/ADOPT_LOOP_2_1_R.md when it matters.")
        if head:
            seen[source]["heads"] = [*[h for h in seen[source].get("heads", []) if h != head], head]
    for line in lines:
        tell(line, flush=True)
    _replace(path, seen)
    return lines


def _state(session, folder):
    return folder / (re.sub(r"[^A-Za-z0-9-]", "", str(session))[:80] or "unknown") / "state.json"


def _owed(session, folder=STATE):
    path = _state(session, folder)
    return load(path)["required"] if path.is_file() else []


def remember(session, result, folder=STATE, since=0):
    """Add what this prompt's route requires to what the session already owes, less what the person set aside."""
    path = _state(session, folder)
    state = load(path) if path.is_file() else {"required": [], "blocks": 0}
    state["required"] = list(dict.fromkeys(state["required"] + result["required"]))
    state["blocks"] = 0                     # a new prompt is a new chance to finish properly
    if state.get("waived"):                 # close the last choice here, in case its turn never reached the Stop hook
        state["excused"] = _excused(state, since)
    state["since"] = since                  # where this prompt starts in the session log
    aside = result.get("waived", [])                      # this prompt's own choice; the last one does not carry over
    state["waived"] = ["*"] if "*" in aside else [n for n in state["required"] if n in aside]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state), encoding="utf-8")


def _excused(state, end):
    """The [start, end, names] spans of the log whose edits the person set aside; "*" is every skill."""
    spans = [x for x in state.get("excused", []) if x[0] != state.get("since", 0)]
    if state.get("waived"):
        spans.append([state.get("since", 0), end, state["waived"]])
    else:
        spans = state.get("excused", [])
    return spans


def skipped(message):
    """{name: why} for each "skipped <name>: <why>" line. A reason is kept with the record; it does not meet the route."""
    found = re.findall(r"(?im)^[\W_]*skipped[\s`*]+([a-z0-9][a-z0-9-]*)[\s`*]*([:(])[ \t]*(\S.*?)\s*$", message or "")
    return {name: why.removesuffix(")") if mark == "(" else why for name, mark, why in found}


def edited(event):
    """Did this log line change a file through an edit tool? Codex logs a FileChange, or wraps apply_patch in `exec`."""
    payload = event.get("payload")
    item = payload.get("item") if isinstance(payload, dict) else None
    if isinstance(item, dict) and item.get("type") in ("FileChange", "file_change"):
        return True
    return any(name in EDITS or "tools.apply_patch(" in str(args) for name, args in _calls(event))


def gate(payload, known, folder=STATE):
    """The Stop hook. Returns what to print: a block with its reason, or nothing."""
    session = payload.get("session_id")
    path = _state(session, folder)
    if not path.is_file():
        return {}
    state = load(path)
    transcript = payload.get("transcript_path")
    events = list(_json_lines(transcript)) if transcript and pathlib.Path(transcript).is_file() else []
    edits = [i for i, e in enumerate(events) if isinstance(e, dict) and edited(e)]
    changed = bool(edits)
    found = observed([e for e in events if isinstance(e, dict)], known)
    opened = {name for kind, name, _ in found if kind == "skill"}
    if any(kind == "mcp" and CONTEXT7.fullmatch(name) for kind, name, _ in found):
        opened.add("context7")
    reasons = {**state.get("reasons", {}), **skipped(payload.get("last_assistant_message"))}
    # The person's choice excuses the edits made for the prompt that said it: no earlier ones, no later ones.
    excused = _excused(state, len(events))
    covered = {n: [i for i in edits if any(a <= i < b and {n, "*"} & set(names) for a, b, names in excused)]
               for n in state["required"]}
    owed = [n for n in state["required"] if len(covered[n]) < len(edits)]
    unmet = [n for n in owed if n not in opened]
    block = bool(unmet) and state["blocks"] < BLOCKS
    state["blocks"] += block
    left = any(covered[n] and n not in opened for n in state["required"])
    state.update(changed=changed, opened=sorted(opened), reasons=reasons, unmet=unmet, excused=excused,
                 outcome="unverifiable" if not events else "sent back" if block else "unmet" if unmet
                         else "waived" if left else "met",
                 transcript_read=bool(events))
    path.write_text(json.dumps(state), encoding="utf-8")
    if not block:
        return {}
    return {"decision": "block", "reason": f"Skill route not met: {', '.join(unmet)}. Open each one and apply it. "
            "If one cannot be used, say \"skipped <name>: <why>\"; it is then recorded as unmet."}


def main(argv):
    table, manifest = load(MAP), load(MANIFEST)
    if argv[:1] in (["--where"], ["--receipt"]):
        # Its own strict parser: a mistyped option must be refused, never read as part of the task.
        a = argparse.ArgumentParser(prog="route.py " + argv[0], allow_abbrev=False)
        a.add_argument("task")
        if argv[0] == "--receipt":
            a.add_argument("--events", nargs="+", required=True)
            a = a.parse_args(argv[1:])
            if not a.task.strip():                  # an unset variable would require almost nothing
                sys.exit("give the task the session was given")
            result = receipt(a.task, table, session_events(a.events))
            print(json.dumps(result))
            sys.exit(0 if result["outcome"] == "met" else 1)
        a.add_argument("--data", choices=["private", "code"], action="append", default=[],
                       help="code: only source, public text and made-up test data, so it may leave the workstation")
        a.add_argument("--shareable", action="store_true", help="the text may go to a free model, as for jarvis.delegate")
        a.add_argument("--conserve", action="store_true", help="the promotional credit is nearly gone")
        a.add_argument("--without", action="append", default=[], help="places not available now, comma separated")
        names = a.parse_args(argv[1:])
        off = [x for value in names.without for x in value.split(",") if x]
        if len(names.data) > 1 or not names.task.strip():
            a.error("give one task and at most one --data")
        if set(off) - {"cloud", "local", "codex", "freellmapi"}:
            a.error("--without takes cloud, local, codex, freellmapi")
        placed = where(names.task, table["where"], next(iter(names.data), None), names.shareable, off)
        print(json.dumps(placed | allowance(table["where"]["allowance"], names.conserve)))
    elif "--usage" in argv:
        print(json.dumps(usage(logs(), installed() | {c["name"] for c in manifest["capabilities"]}), indent=1))
    elif "--discover" in argv:
        print("not in the registry:", ", ".join(unknown(installed(), manifest)) or "none")
        if "--upstream" in argv:
            for row in upstream(manifest):
                print(f"{row['state']:12} {row['source']}  ({len(row['skills'])} skills)")
    elif "--stop" in argv:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
        print(json.dumps(gate(payload, installed() | {c["name"] for c in manifest["capabilities"]})))
    elif "--hook" in argv:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
        host = "codex" if "turn_id" in payload else "claude"
        have = installed(host)
        result = route(payload.get("prompt", ""), table, have, host, no_gain(manifest))
        result["waived"] = waived(payload.get("prompt", ""), _owed(payload.get("session_id")) + result["required"])
        log = payload.get("transcript_path")
        since = sum(1 for _ in _json_lines(log)) if log and pathlib.Path(log).is_file() else 0
        remember(payload.get("session_id"), result, since=since)
        aside = result["waived"]
        print(brief({**result, "required": [n for n in result["required"] if "*" not in aside and n not in aside]}, table))
        new = unknown(have, manifest)
        if new:
            print(f"{len(new)} installed skills are not assessed yet: {', '.join(new[:5])}. "
                  "Assess before relying on them (docs/ADOPT_LOOP_2_1_R.md).")
        if os.environ.get("SKILL_UPSTREAM") != "off":
            try:
                watch(manifest)
            except Exception as e:          # a check for news must never cost the person their prompt
                print(f"The upstream skill check failed ({type(e).__name__}).", file=sys.stderr)
    else:
        words = [a for a in argv if a != "--record"]
        if not words:
            sys.exit(__doc__)
        result = route(" ".join(words), table, installed(this_host()), this_host(), no_gain(manifest))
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
