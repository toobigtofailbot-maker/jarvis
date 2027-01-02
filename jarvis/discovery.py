"""Private discovery intake: links, ideas, media and Instagram exports become records with evidence and decisions.

Everything lives in one private folder outside Git. Nothing here fetches a URL, sends data anywhere,
follows what captured content says, or creates tasks: Hermes stays the only task system.

python -m jarvis.discovery add URL|--idea TEXT [--collection NAME] [--note TEXT]
python -m jarvis.discovery sync                      inbox, media and export folders
python -m jarvis.discovery analyze [ID]              local speech, on-screen text and visual reading
python -m jarvis.discovery assess ID FILE            record a researched decision
python -m jarvis.discovery show [ID] | digest
"""
import argparse, collections, contextlib, csv, datetime, hashlib, io, itertools, json, os, pathlib, re, signal, subprocess, sys, tempfile, urllib.parse, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAX_FILE, MAX_EXPORT, MAX_ROWS, MAX_TEXT = 8 << 20, 64 << 20, 10000, 16000
MEDIA = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".m4a", ".mp3", ".wav", ".jpg", ".jpeg", ".png"}
INSTAGRAM = {"instagram.com", "www.instagram.com", "m.instagram.com"}
POST = re.compile(r"/(?:(?!share/)[A-Za-z0-9_.]+/)?(reel|reels|p|tv)/([A-Za-z0-9_-]{3,80})/?")
DISPOSITIONS = ("KEEP", "ADAPT", "ADOPT", "REPLACE", "BENCHMARK", "REFERENCE", "REJECT", "DEFER")
CLAIMS = ("verified", "unverified", "contradicted")
PROJECT = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")


def home():
    path = pathlib.Path(os.environ.get("JARVIS_DISCOVERY_HOME")
                        or pathlib.Path.home() / "iCloudDrive/Business/AI_Projects/jarvis-private/discovery").resolve()
    if any((p / ".git").exists() for p in (path, *path.parents)):
        raise ValueError("the private discovery folder must be outside a Git checkout")
    return path


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def clean(value, limit=MAX_TEXT):
    """Captured text is data. Control characters, including terminal escapes, never survive."""
    if value is None:
        return ""
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError("expected text within the size limit")
    return "".join(c for c in value if c in "\n\t" or c.isprintable()).strip()


def scrub(value):
    """The same rule for everything read out of a media file."""
    if isinstance(value, dict):
        return {scrub(k): scrub(v) for k, v in value.items()}
    if isinstance(value, list):
        return [scrub(v) for v in value]
    return clean(value, 10 ** 6) if isinstance(value, str) else value


def canonical_url(raw):
    raw = clean(raw, 4096)
    p = urllib.parse.urlsplit(raw)
    if any(c.isspace() for c in raw) or p.scheme != "https" or not p.hostname or "@" in p.netloc or p.port not in (None, 443):
        raise ValueError("expected a plain HTTPS address without credentials")
    name = p.hostname.rstrip(".")
    # A share link names a token, not the post, so it is kept as an ordinary address without its parameters.
    if name not in INSTAGRAM and ("/" in p.fragment or "!" in p.fragment):      # the part after '#' names the page there
        raise ValueError("an address that depends on the part after '#' cannot be kept safely")
    if name in INSTAGRAM and not p.path.startswith("/share/"):
        m = POST.fullmatch(p.path)
        if not m:
            raise ValueError("expected a direct Instagram post or reel address")
        kind, code = ("p" if m[1] == "p" else "reel"), m[2]
        return f"instagram:{code}", f"https://www.instagram.com/{kind}/{code}/"
    query = [] if name in INSTAGRAM else urllib.parse.parse_qsl(p.query, keep_blank_values=True)
    # Only parameters that name the thing are kept. Anything else may carry a token.
    keep = [(k, v) for k, v in query if name in ("youtube.com", "www.youtube.com") and k in ("v", "list", "search_query")]
    if any(not k.startswith("utm_") and (k, _) not in keep and k not in ("t", "si", "feature") for k, _ in query):
        raise ValueError("remove the part after '?' first: it may carry a private token")
    host = f"[{name}]" if ":" in name else name
    url = urllib.parse.urlunsplit(("https", host, p.path or "/", urllib.parse.urlencode(keep), ""))
    return "url:" + digest(url)[:24], url


# ---------- the store: one JSON file per item ----------

def record_path(item_id):
    # Post codes differ by case alone and Windows file names do not, so the name carries a hash of the exact id.
    return home() / "records" / f'{re.sub(r"[^A-Za-z0-9_-]", "-", item_id)}-{digest(item_id)[:8]}.json'


def load(item_id):
    path = record_path(item_id)
    if not path.is_file():
        raise ValueError("no such item")
    return json.loads(path.read_text(encoding="utf-8"))


def items():
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((home() / "records").glob("*.json"))]


def inside(path):
    """A link or junction must not lead a read or a write out of the private folder."""
    return not path.is_symlink() and path.resolve().is_relative_to(home())


def write(path, text):
    if not inside(path.parent):
        raise ValueError("a folder inside the private folder points somewhere else")
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")      # always a new file, never a planted link
    with open(handle, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(temp, path)


def save(item):
    write(record_path(item["id"]), json.dumps(item, ensure_ascii=False, indent=1))


@contextlib.contextmanager
def locked():
    """One command changes records at a time. The system releases the lock if a command dies."""
    with open(pathlib.Path(tempfile.gettempdir()) / f"jarvis-discovery-{digest(str(home()))[:16]}.lock", "a+b") as f:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)      # waits about 10 s, then refuses
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        yield


# A comma or a second scheme ends an address, so two pasted together are two.
LINK = re.compile(r"(?i)https?://(?:(?!https?://|,(?:\s|$|https?://))[^\s<>\"])+")


def bare(link):
    """An address as it may sit inside a note: no sign-in, no sharing or token parameters."""
    p = urllib.parse.urlsplit(link)
    name = (p.hostname or "").rstrip(".")
    video = name in ("youtube.com", "www.youtube.com")
    query = urllib.parse.urlencode([(k, v) for k, v in urllib.parse.parse_qsl(p.query) if video and k in ("v", "list", "search_query")])
    return urllib.parse.urlunsplit((p.scheme, p.netloc.rsplit("@", 1)[-1], p.path, query, ""))


def unshare(text):
    """Sharing parameters identify the sharer, and others may be tokens."""
    return LINK.sub(lambda m: bare(m[0]), text)


def capture(row, source="manual"):
    """Store one capture. The same thing twice is one item; each different way it arrived is kept."""
    if not isinstance(row, dict):
        raise ValueError("expected an object")
    url, text = clean(row.get("url"), 4096), clean(row.get("text"))
    if not url and (found := LINK.search(text)):      # a share sheet sends "caption https://..."
        url, text = found[0], (text[:found.start()] + text[found.end():]).strip()
    note = clean(row.get("note"))
    # Sharing parameters identify the sharer. They do not belong in notes or ideas either.
    note, text = unshare(note), unshare(text)
    if url:
        item_id, value = canonical_url(url)
        kind, payload, note = "url", {"url": value}, "\n".join(filter(None, (note, text)))
    elif text:
        kind, item_id, payload = "idea", "idea:" + digest(text)[:24], {"text": text}
    else:
        raise ValueError("empty capture")
    label = clean(row.get("collection"), 256)
    seen = {"source": clean(row.get("source"), 80) or source, "collection": label or None,
            "collection_id": clean(row.get("collection_id"), 256) or None, "note": note or None,
            "topic": clean(row.get("topic"), 256) or None, "saved_at": clean(row.get("saved_at"), 80) or None,
            "event_id": clean(row.get("source_event_id"), 256) or None}
    return put(item_id, kind, payload, seen)


def put(item_id, kind, payload, seen):
    path = record_path(item_id)
    item = load(item_id) if path.is_file() else {"id": item_id, "kind": kind, "payload": payload, "seen": [],
                                                  "evidence": None, "assessments": [], "created_at": now()}
    key = digest(seen)[:24]
    if any(s["key"] == key for s in item["seen"]):
        return item_id, False
    item["seen"].append({**seen, "key": key, "captured_at": now()})
    save(item)
    return item_id, True


# ---------- sources ----------

def read(path, limit=MAX_FILE):
    if path.stat().st_size > limit:
        raise ValueError("file too large")
    return path.read_bytes().decode("utf-8-sig")


def rows(path):
    body = read(path)
    if path.suffix.lower() == ".csv":
        return list(itertools.islice(csv.DictReader(io.StringIO(body)), MAX_ROWS + 1))
    if path.suffix.lower() == ".json":
        data = json.loads(body)
        data = data.get("items", data) if isinstance(data, dict) else data
        return data if isinstance(data, list) else [data]
    first, _, rest = body.strip().partition("\n")
    if LINK.fullmatch(first.strip()) and rest.strip():      # the shortcut: one link, then the owner's note about it
        return [{"url": first.strip(), "note": rest.strip()}]
    links = LINK.findall(body)
    words = LINK.sub("", body).strip(" ,\n")      # one post's record does not carry another's address
    return [{"url": link, "note": words} for link in links] if len(links) > 1 else [{"text": body}]


def unmangle(text):
    """Meta's export writes each UTF-8 byte as its own character."""
    try:
        return text.encode("latin-1").decode("utf-8")
    except (UnicodeDecodeError, UnicodeEncodeError):
        return text


def labelled(entry, label):
    for value in entry.get("label_values") or []:
        if value.get("label") == label:
            return value.get("href") or value.get("value") or ""
    return ""


def export_posts(data):
    """saved_posts.json, current and older layout. -> [(url, saved timestamp, caption)], None for a bad entry"""
    older = isinstance(data, dict) and isinstance(data.get("saved_saved_media"), list)
    if not older and not isinstance(data, list):
        raise ValueError("unrecognised saved-posts layout")
    for entry in data["saved_saved_media"] if older else data:
        try:
            if older:
                on = (entry.get("string_map_data") or {}).get("Saved on") or {}
                yield on.get("href"), on.get("timestamp"), ""
            else:
                yield labelled(entry, "URL"), entry.get("timestamp"), unmangle(labelled(entry, "Caption"))
        except (AttributeError, TypeError):
            yield None


def export_collections(data):
    """saved_collections.json, current layout. -> [(collection name, collection id, [urls])]"""
    if not isinstance(data, list):
        raise ValueError("unrecognised collections layout")
    for entry in data:
        try:
            media = [v for v in entry.get("label_values") or [] if v.get("title") == "Media"]
            urls = [labelled({"label_values": post.get("dict")}, "URL") if isinstance(post, dict) else ""
                    for group in media for post in group.get("dict") or []]
            name = unmangle(labelled(entry, "Name"))
            if name:
                yield name, str(entry.get("fbid") or ""), urls
            elif urls:
                yield None      # a collection that cannot be named is reported, not dropped in silence
        except (AttributeError, TypeError):
            yield None


def export_files(path, stats):
    """The saved files from a .zip or an unpacked folder, every copy of each. Nothing is extracted to disk."""
    wanted, found, total = ("saved_posts.json", "saved_collections.json"), collections.defaultdict(list), 0

    def take(name, size, body):
        nonlocal total
        total += size
        if total > MAX_EXPORT:
            raise ValueError("export too large")
        try:
            found[name].append(json.loads(body()))
        except Exception:      # a damaged member (zlib, encryption, nesting) does not cost the others
            stats["unreadable_files"] += 1

    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                if (name := info.filename.rsplit("/", 1)[-1]) in wanted:
                    take(name, info.file_size, lambda info=info: z.read(info))
    else:
        for f in (path.rglob("*.json") if path.is_dir() else [path]):
            if f.name in wanted and inside(f):
                take(f.name, f.stat().st_size, lambda f=f: read(f, MAX_EXPORT))
    return found


def import_export(path):
    """Saved posts and collection membership. Reports what it could not read instead of guessing."""
    stats, posts, members = collections.Counter(new=0), {}, {}
    found = export_files(path, stats)
    if not found:
        raise ValueError("no readable saved_posts.json or saved_collections.json in this export")
    def readable(name, parse):
        for data in found.get(name, []):
            try:
                yield from list(parse(data))
            except (ValueError, TypeError, KeyError, AttributeError):
                stats["unreadable_files"] += 1

    for row in readable("saved_posts.json", export_posts):
        stats["saved_posts"] += 1
        try:
            url, stamp, caption = row
            posts.setdefault(canonical_url(url or "")[0], {})[(url, stamp, caption)] = None
        except (ValueError, TypeError):
            stats["unreadable"] += 1
    for shelf in readable("saved_collections.json", export_collections):
        if shelf is None:
            stats["unreadable"] += 1
            continue
        name, cid, urls = shelf
        stats["collections"] += 1
        for url in urls:
            stats["memberships"] += 1
            try:
                members.setdefault(canonical_url(url)[0], {})[(name, cid, url)] = None
            except ValueError:
                stats["unreadable"] += 1
    for item_id in sorted(posts.keys() | members.keys()):
        for url, stamp, caption in posts.get(item_id, [(None, None, "")]):
            saved = ""
            if isinstance(stamp, (int, float)) and 0 < stamp < 1e11:
                saved = datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).isoformat()
            for name, cid, member_url in members.get(item_id) or [("", "", url)]:
                try:    # one odd row is counted, it does not end the import
                    stats["new"] += capture({"url": url or member_url, "collection": name[:256], "collection_id": cid,
                                             "note": caption[:MAX_TEXT], "saved_at": saved}, "instagram-export")[1]
                except (ValueError, TypeError):
                    stats["unreadable"] += 1
    stats["items"] = len(posts.keys() | members.keys())
    stats["in_a_collection_but_not_in_saved_posts"] = len(members.keys() - posts.keys())
    write(home() / "imports" / f"{digest([sorted(posts), sorted((k, list(v)) for k, v in members.items())])[:16]}.json",
          json.dumps({"at": now(), "source": path.name, "counts": stats,
                      "memberships": {k: sorted(n for n, _, _ in v) for k, v in members.items()}}, ensure_ascii=False, indent=1))
    return dict(stats)


def file_sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fold(post, stray):
    """Move a stand-alone media record into its post, with all it holds. Safe to repeat after a failed delete."""
    known = {s["key"] for s in post["seen"]}
    post["seen"] += [s for s in stray["seen"] if s["key"] not in known]
    for entry in stray.get("history", []) + stray["assessments"]:
        if entry not in post["assessments"] + post.get("history", []):
            decide(post, entry)
    post["evidence"] = post["evidence"] or stray["evidence"]      # analysed while the merge was half done
    save(post)
    record_path(stray["id"]).unlink()


def add_media(path, item_id=None, linked=None):
    """Attach a media file to an item, matched by post code in the file name, or make it its own item.

    `linked` names the post instead; an empty string means join nothing."""
    if path.suffix.lower() not in MEDIA or path.is_symlink() or not path.is_file():
        raise ValueError("not a supported media file")
    sha = file_sha(path)
    existing = items()
    # The whole post code: ABC is not a match for ABC123.mp4. A name with two codes settles nothing.
    named = [i for i in existing if i["id"].startswith("instagram:")
             and re.search(rf"(?<![A-Za-z0-9_-]){re.escape(i['id'][10:])}(?![A-Za-z0-9_-])", path.stem)]
    post = (named[0] if len(named) == 1 else None) if linked is None else load(linked) if linked else None
    here = {"path": str(path.resolve()), "sha256": sha}

    def arrived(target):        # every file name the material came in under stays on record
        put(target, "media", {}, {"source": "media-folder", "collection": None, "collection_id": None,
                                  "note": f"file: {path.name}", "topic": None, "saved_at": None, "event_id": sha[:24]})

    same = [i for i in existing if (i.get("media") or {}).get("sha256") == sha]
    if owner := next((i for i in same if not i["id"].startswith("media:")), None):
        for stray in [i for i in same if i["id"].startswith("media:")]:      # left by an interrupted merge
            fold(owner, stray)
        same = [i for i in same if not i["id"].startswith("media:")]
    if held := next(iter(same), None):
        for holder in same:      # two posts may share one file: a rename or move must reach both
            old = pathlib.Path(holder["media"]["path"])
            if str(old) != here["path"] and (not inside(old) or not old.is_file() or file_sha(old) != sha):
                holder["media"] = here
                save(holder)
        if post and not post.get("media"):      # the post arrived after the file, or two posts share one file
            post.update(media=here, evidence=held["evidence"])
            save(post)
            if held["id"].startswith("media:"):
                fold(post, held)
            arrived(post["id"])
            return post["id"], True
        owner = next((i for i in same if post and i["id"] == post["id"]), held)
        arrived(owner["id"])
        return owner["id"], False
    if not item_id and post:
        # A second file for the same post is kept on its own, never swapped in over an analysed one.
        busy = post.get("media") and (post["evidence"] or post["assessments"] or (post["media"]["path"] != here["path"]
                                                          and pathlib.Path(post["media"]["path"]).is_file()))
        item_id = None if busy else post["id"]
    item_id = item_id or f"media:{sha[:24]}"
    arrived(item_id)
    item = load(item_id)
    item["media"], item["evidence"] = here, None
    save(item)
    return item_id, True


def add_clip(path, words, errors):
    """A video and the words saved beside it. One link in them joins the two; nothing is ever guessed.

    `words` is None when the text beside it could not be read."""
    where = f"{path.parent.name}/{path.name}"
    linked, found = None, LINK.findall(words or "")
    if words is None:
        linked = ""
        errors.append(f"{where}: the text beside it could not be read or fits several files, so it was not joined")
    elif found:
        linked = ""      # the file name must not decide what the owner's links left open
        try:
            if len({canonical_url(link)[0] for link in found}) > 1:
                errors.append(f"{where}: several links beside it, so it was not joined")
            else:
                linked = capture({"url": found[0], "note": LINK.sub("", words).strip(" ,\n")}, "iphone")[0]
        except ValueError:
            errors.append(f"{where}: a link beside it was refused, so it was not joined")
    item_id, new = add_media(path, linked=linked)
    # Words whose links were not followed stay in their file only: a record could later carry them to the wrong post.
    sha = (load(item_id).get("media") or {}).get("sha256")
    alone = sum((i.get("media") or {}).get("sha256") == sha for i in items()) == 1      # else whose words are they?
    if (words or "").strip() and linked is None and alone:
        put(item_id, "media", {}, {"source": "iphone", "collection": None, "collection_id": None,
                                  "note": unshare(clean(words)), "topic": None, "saved_at": None, "event_id": None})
    return new


def sync():
    """Read the three folders. Safe to run again: nothing is moved or deleted and nothing is counted twice."""
    report, errors = collections.Counter(), []
    if not home().is_dir():
        raise ValueError("the private folder was not found: check iCloud Drive or JARVIS_DISCOVERY_HOME")
    for folder in ("inbox", "media", "exports"):
        if inside(home() / folder):
            (home() / folder).mkdir(exist_ok=True)

    def each(folder):
        found = sorted(p for p in (home() / folder).glob("*") if not p.name.startswith("."))
        errors.extend(f"{folder}/{p.name}: points outside the private folder" for p in found if not inside(p))
        return [p for p in found if inside(p)]

    inbox, media = each("inbox"), each("media")
    clips = [p for p in inbox if p.suffix.lower() in MEDIA] + media      # the phone may save both to the inbox
    named = lambda p: (p.parent, os.path.normcase(p.stem))      # as the file system compares names
    texts = {named(p): p for p in inbox + media if p.suffix.lower() == ".txt"}      # x.TXT counts too
    beside = {c: texts[named(c)] for c in clips if c.suffix.lower() in MEDIA and named(c) in texts}
    for path in inbox:
        if path in clips or path in beside.values():
            continue
        try:
            if not path.is_file() or path.suffix.lower() not in (".json", ".txt", ".csv"):
                raise ValueError("unsupported inbox file")
            batch = rows(path)
            if len(batch) > MAX_ROWS:
                raise ValueError("too many rows")
        except Exception as e:      # any one bad file is reported; the others are still read
            errors.append(f"inbox/{path.name}: {type(e).__name__}")
            continue
        for row in batch:
            try:
                report["captured" if capture(row, "inbox")[1] else "already_known"] += 1
            except Exception:
                errors.append(f"inbox/{path.name}: a row was refused")
    for path in each("exports"):
        if path.is_dir() or path.suffix.lower() in (".zip", ".json"):
            try:
                counts = import_export(path)
                report["from_exports"] += counts["new"]
                if lost := counts.get("unreadable", 0) + counts.get("unreadable_files", 0):
                    errors.append(f"exports/{path.name}: {lost} entries or files could not be read")
            except Exception as e:
                errors.append(f"exports/{path.name}: {type(e).__name__}")
    shared = collections.Counter(beside.values())
    for path in clips:
        if path in beside.values():
            continue
        try:
            words = None if path in beside and shared[beside[path]] > 1 else read(beside[path]) if path in beside else ""
        except Exception:
            words = None
        try:
            report["media_added"] += add_clip(path, words, errors)
        except Exception:
            errors.append(f"{path.parent.name}/{path.name}: refused")
    result = {"at": now(), **report, "errors": errors}
    write(home() / "last-sync.json", json.dumps(result, ensure_ascii=False, indent=1))
    return result


# ---------- analysis and decisions ----------

def tree_of(p):
    """-> a function that stops p and all it started, also after p itself has gone."""
    if os.name != "nt":
        def stop():
            with contextlib.suppress(ProcessLookupError):
                os.killpg(p.pid, signal.SIGKILL)
        return stop
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
    k.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
    k.TerminateJobObject.argtypes = (wintypes.HANDLE, wintypes.UINT)
    k.CloseHandle.argtypes = (wintypes.HANDLE,)
    job = k.CreateJobObjectW(None, None)
    if not job or not k.AssignProcessToJobObject(job, int(p._handle)) and p.poll() is None:
        p.kill()
        raise OSError("the extractor could not be put under control")

    taskkill = pathlib.Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32/taskkill.exe"

    def stop():
        if p.poll() is None:      # also reaches anything started before the job took hold
            subprocess.run([str(taskkill), "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        k.TerminateJobObject(job, 1)
        k.CloseHandle(job)
    return stop


def run_tree(cmd, timeout, env):
    """subprocess.run, but nothing the command started outlives it: a model runner would live on otherwise."""
    p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         encoding="utf-8", errors="replace", env=env, start_new_session=os.name != "nt")
    stop = tree_of(p)
    try:
        out, err = p.communicate(timeout=timeout)
    finally:
        stop()
        p.wait()
    return subprocess.CompletedProcess(cmd, p.returncode, out, err)


def media_tool(path, out, models="models"):
    """Decoding untrusted media happens in a separate process with its own pinned libraries and no downloads."""
    env = pathlib.Path(os.environ.get("JARVIS_DISCOVERY_ENV") or ROOT.parent / "discovery-env")
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        raise ValueError("the media tools are not installed: see tools/discovery/README.md")
    (out / "evidence.json").unlink(missing_ok=True)      # never read an earlier run's answer
    keep = {k: os.environ[k] for k in ("SYSTEMROOT", "PATH", "TEMP", "TMP", "HOME", "USERPROFILE", "LOCALAPPDATA") if k in os.environ}
    # Longer than the extractor's own 1800 s limit, so this only fires when that one did not.
    r = run_tree([str(python), "-I", str(ROOT / "tools/discovery/media.py"), str(path), str(out), str(env / models)],
                 2000, {**keep, "HF_HUB_OFFLINE": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    written = out / "evidence.json"
    result = json.loads(written.read_text(encoding="utf-8")) if written.is_file() else {}
    if r.returncode:
        failures = result.get("failures") if isinstance(result, dict) else None
        why = (failures.get("input") if isinstance(failures, dict) else None) or (r.stderr.strip().splitlines() or ["no message"])[-1]
        raise ValueError("analysis failed: " + str(why)[:300])
    return result


# Instagram's own buttons and counts, which a screen recording puts over the picture.
BUTTONS = re.compile(r"(?i)\s*(reels|follow|following|like|comment|share|send|save|remix|for you|\d[\d.,]*\s?[km])\s*")


def tidy(evidence):
    """The extractor's answer is model output: keep only the shapes the rest of this file reads."""
    if not isinstance(evidence, dict):
        raise ValueError("the analysis did not return a record")
    worded = lambda rows: [r for r in rows if isinstance(r, dict) and isinstance(r.get("text"), str) and r["text"].strip()] if isinstance(rows, list) else []
    speech = evidence.get("speech") if isinstance(evidence.get("speech"), dict) else {}
    seen = evidence.get("visual")
    said = seen.get("description") if isinstance(seen, dict) else seen      # the extractor returns a description
    shaped = {"speech": {**speech, "segments": worded(speech.get("segments"))},
              "screen_text": [r for r in worded(evidence.get("screen_text")) if not BUTTONS.fullmatch(str(r["text"]))],
              "visual": seen if isinstance(said, str) and said.strip() else None,
              "failures": evidence.get("failures") if isinstance(evidence.get("failures"), dict) else {}}
    return {**evidence, **{k: v for k, v in shaped.items() if k in evidence}}


def analyze(item_id=None, tool=media_tool, visual=False):
    """Speech and on-screen text first. The picture model is slow, so it runs for one named item, only when asked."""
    if visual and not item_id:
        raise ValueError("name the item: the visual pass is for one that speech and text did not explain")
    done, failed, partial = [], {}, {}
    chosen = [load(item_id)] if item_id else [i for i in items() if i.get("media") and not i["evidence"]]
    for item in chosen:
        if not item.get("media"):
            raise ValueError("this item has no media yet: put the file in the media folder and sync")
        path = pathlib.Path(item["media"]["path"])
        try:
            sha, out = item["media"]["sha256"], home() / "evidence" / record_path(item["id"]).stem
            if not inside(path) or not inside(out):
                raise ValueError("the media or evidence path points outside the private folder")
            if file_sha(path) != sha:
                raise ValueError("the media file changed since it was added")
            if visual:
                if not item["evidence"]:
                    raise ValueError("analyze it without --visual first")
                out = out.with_name(out.name + "-visual")      # the first pass's files stay as they are
                if not inside(out):
                    raise ValueError("the evidence path points outside the private folder")
            evidence = tidy(scrub(tool(path, out, "visual-models") if visual else tool(path, out)))
            if visual and not evidence.get("visual"):
                raise ValueError("no picture description: " + str((evidence.get("failures") or {}).get("visual") or "empty")[:300])
            if file_sha(path) != sha:
                raise ValueError("the media file changed during analysis")
            with locked():
                item = load(item["id"])         # analysis is slow: keep what arrived in the meantime
                if item["media"]["sha256"] != sha:
                    raise ValueError("the media was replaced during analysis")
                if kept := item["evidence"]:      # the same file: a run that failed at a part must not erase it
                    for part in ("speech", "screen_text", "visual"):
                        now_read = evidence.get(part)
                        if part == "speech":
                            now_read = (now_read or {}).get("segments")
                        if not now_read and kept.get(part):
                            evidence[part] = kept[part]
                if visual:      # that folder holds the picture model only, so nothing else is taken from it
                    kept = item["evidence"]
                    failures = {k: v for k, v in (kept.get("failures") or {}).items() if k != "visual"}
                    evidence = {**kept, "visual": evidence["visual"], "failures": failures}
                item["evidence"] = evidence
                save(item)
            done.append(item["id"])
            if lost := item["evidence"].get("failures"):
                partial[item["id"]] = lost       # analyze ID again once the cause is fixed
        except (ValueError, OSError, subprocess.TimeoutExpired) as e:
            failed[item["id"]] = str(e)[:300]
    return {"analyzed": done, "partial": partial, "failed": failed}


def decide(item, entry):
    """One current decision per project and candidate, the newest; earlier ones stay as history."""
    def same(a):
        return (a["project"], a["candidate"]) == (entry["project"], entry["candidate"])

    rivals = sorted([a for a in item["assessments"] if same(a)] + [entry], key=lambda a: a["at"])
    item.setdefault("history", []).extend(rivals[:-1])
    item["assessments"] = [a for a in item["assessments"] if not same(a)] + rivals[-1:]


def assess(item_id, body):
    """A researched decision for one project. The project is the operator's choice, never read from the content."""
    item = load(item_id)
    project, decision = body.get("project") or "unmapped", body.get("disposition")
    claims = body.get("claims") or []
    if not PROJECT.fullmatch(project) or decision not in DISPOSITIONS:
        raise ValueError("needs a project name and a disposition from " + ", ".join(DISPOSITIONS))
    if not clean(body.get("reason")) or not clean(body.get("candidate"), 200):
        raise ValueError("needs a candidate and a reason")
    if decision == "DEFER" and not clean(body.get("revisit")):
        raise ValueError("a deferral needs its revisit condition")
    for c in claims:
        if c.get("status") not in CLAIMS or (c["status"] != "unverified" and not clean(c.get("source"), 2000)):
            raise ValueError("each claim is unverified, or verified/contradicted with a source")
    entry = {"project": project, "candidate": clean(body["candidate"], 200).lower(), "disposition": decision,
             "reason": clean(body["reason"]), "claims": [{k: clean(c.get(k)) for k in ("claim", "status", "source")} for c in claims],
             "revisit": clean(body.get("revisit")) or None, "next_action": clean(body.get("next_action")) or None,
             "tested": clean(body.get("tested")) or None, "basis": basis(item), "at": now()}
    for current in item["assessments"]:
        if {**current, "at": None} == {**entry, "at": None}:      # the same decision again is not history
            return current
    decide(item, entry)
    save(item)
    return entry


def routes():
    """Private map of collection name to project name. Unknown collections stay unmapped."""
    path = home() / "routes.json"
    return json.loads(read(path)) if path.is_file() else {}


def summary():
    all_items, table = items(), routes()
    suggested, candidates, decisions = collections.Counter(), collections.defaultdict(list), collections.Counter()
    for item in all_items:
        projects = {table.get(s["collection"], "unmapped") for s in item["seen"] if s["source"] != "media-folder"} or {"unmapped"}
        suggested.update(projects)
        for a in item["assessments"]:
            candidates[a["candidate"]].append((item["id"], a))
            decisions[a["disposition"]] += 1
    waiting_media = [i for i in all_items if i["kind"] == "url" and i["id"].startswith("instagram:") and not i.get("media")]
    return {"items": len(all_items), "kinds": dict(collections.Counter(i["kind"] for i in all_items)),
            "by_project": dict(suggested), "decisions": dict(decisions), "candidates": candidates,
            "waiting_for_media": [i["id"] for i in waiting_media],
            "waiting_for_analysis": [i["id"] for i in all_items if i.get("media") and not i["evidence"]],
            "waiting_for_decision": [i["id"] for i in all_items if not i["assessments"]]}


def leads(item):
    """Public names worth researching that are written out. A tool only spoken of by name is left to the researcher."""
    evidence = item.get("evidence") or {}
    said = [s.get("note") or "" for s in item["seen"] if s["source"] != "media-folder"]
    said += [item["payload"].get("text") or ""]
    said += [str(x.get("text", "")) for x in ((evidence.get("speech") or {}).get("segments") or []) + (evidence.get("screen_text") or [])]
    text = "\n".join(said)
    found = re.findall(r"(?i)\bgithub\.com/[\w.-]+/[\w-]+(?:\.[\w-]+)*", text)
    found += re.findall(r"(?i)\b(?:pip|npm|winget|brew|cargo) (?:install|add|i) (?:(?:-g|-U|--id) )?@?[a-z][\w./-]*[\w]", text)
    return list(dict.fromkeys(found))[:20]


def basis(item):
    """What a decision could actually rest on, so a bare link is never read as a watched video."""
    evidence = item.get("evidence") or {}
    noted = {s["source"] == "instagram-export" for s in item["seen"] if s.get("note") and s["source"] != "media-folder"}
    have = [text for there, text in (
        (False in noted, "a note"), (True in noted, "the caption in the export"),
        (item["kind"] == "idea", "the idea itself"), ((evidence.get("speech") or {}).get("segments"), "speech"),
        (evidence.get("screen_text"), "on-screen text"), (evidence.get("visual"), "a description of the picture")) if there]
    speech = (evidence.get("speech") or {}).get("segments")      # a record of failures alone is not a sighting
    unseen = item["kind"] != "idea" and not (speech or evidence.get("screen_text") or evidence.get("visual"))
    nothing = "the address only" if item["kind"] == "url" else "nothing"
    return (", ".join(have) or nothing) + ("; the content itself was not seen" if unseen else "")


def report():
    """A readable digest in the private folder, so it can be opened on the phone."""
    s, line = summary(), lambda t: " ".join(t.split())[:300]
    out = [f"# Discovery digest, {now()}", "", f"Items: {s['items']} {s['kinds']}", f"By project (from collections): {s['by_project']}",
           f"Decisions: {s['decisions']}", "",
           f"Waiting for media: {len(s['waiting_for_media'])}. Waiting for analysis: {len(s['waiting_for_analysis'])}. "
           f"Waiting for a decision: {len(s['waiting_for_decision'])}.", ""]
    everything = {i["id"]: i for i in items()}
    bare = [i for i in everything.values() if i["kind"] == "url" and not i.get("media") and not i["assessments"]
            and basis(i).startswith("the address only")]
    if bare:
        out += ["## Nothing to go on yet: share these again with a line about them"]
        out += [f"- {line(i['payload'].get('url') or i['id'])}" for i in bare] + [""]
    waiting = [(i, leads(i)) for i in everything.values() if not i["assessments"]]
    if any(found for _, found in waiting):
        out += ["## Named in what you sent, not yet researched"]
        out += [f"- {line(i['id'])}: {line(', '.join(found))}" for i, found in waiting if found] + [""]
    for name, found in sorted(s["candidates"].items()):
        out.append(f"## {line(name)}")
        for item_id, a in found:
            out.append(f"- {a['disposition']} for {a['project']} (from {item_id}): {line(a['reason'])}")
            out.append(f"  - based on: {a.get('basis') or 'not recorded'}")      # as it was when decided
            out += [f"  - next: {line(a['next_action'])}"] if a["next_action"] else []
    text = "\n".join(out) + "\n"
    write(home() / "DIGEST.md", text)
    return text


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    add = sub.add_parser("add")
    add.add_argument("url", nargs="?")
    for name in ("idea", "collection", "topic", "note"):
        add.add_argument("--" + name)
    sub.add_parser("sync")
    an = sub.add_parser("analyze")
    an.add_argument("id", nargs="?")
    an.add_argument("--visual", action="store_true")
    a = sub.add_parser("assess")
    a.add_argument("id")
    a.add_argument("file", type=pathlib.Path)
    sub.add_parser("show").add_argument("id", nargs="?")
    sub.add_parser("digest")
    args = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        guard = locked() if args.cmd in ("add", "sync", "assess") else contextlib.nullcontext()
        with guard:
            if args.cmd == "add":
                item_id, new = capture({"url": args.url, "text": args.idea, "collection": args.collection,
                                        "topic": args.topic, "note": args.note})
                out = {"id": item_id, "new": new}
            elif args.cmd == "assess":
                if any((d / ".git").exists() for d in args.file.resolve().parents):
                    raise ValueError("keep decision files in the private folder, not in a Git checkout")
                out = assess(args.id, json.loads(read(args.file)))
            elif args.cmd == "show":
                out = load(args.id) if args.id else {k: v for k, v in summary().items() if k != "candidates"}
            elif args.cmd == "digest":
                print(report(), end="")
                return 0
            else:
                out = sync() if args.cmd == "sync" else analyze(args.id, visual=args.visual)
    except (ValueError, OSError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 1 if out.get("errors") or out.get("failed") else 0


if __name__ == "__main__":
    sys.exit(main())
