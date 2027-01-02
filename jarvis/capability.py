"""ADOPT LOOP 2.1-R capability runtime.

need -> registry -> discover -> screen -> isolated install -> functional test -> comparison
-> scoped activation -> admission on every use -> disable / revoke / replace.

Candidate code only ever runs in a container with no network, no credentials, a read-only
root and read-only inputs. Admission re-hashes the installed artifact on every use.
"""
import argparse, datetime, functools, hashlib, http.client, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request, uuid

from .control import Control, Scope

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMAGE = "jarvis-sandbox:dev"


MAX_OUTPUT = 8_000_000


class Denied(RuntimeError):
    pass


class SandboxUnavailable(RuntimeError):
    """Docker could not start the container: says nothing about the code that was to run."""


@functools.cache
def cpus():
    """At most 4. Docker refuses to start a container that asks for more than the host has."""
    try:
        r = subprocess.run(["docker", "info", "--format", "{{.NCPU}}"], capture_output=True, text=True, timeout=60)
        count = int(r.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        raise SandboxUnavailable(f"docker does not answer: {e}"[:400]) from None
    if r.returncode or count < 1:       # an unreachable daemon reports 0, which `docker run` reads as no limit
        raise SandboxUnavailable(f"docker does not answer: {r.stderr.strip()}"[:400])
    return str(min(4, count))


def sandbox(argv, *, cap=None, src=None, out=None, timeout=120):
    """Run untrusted code. Raises subprocess.TimeoutExpired; the container never outlives the call."""
    name = "jarvis-box-" + uuid.uuid4().hex[:12]
    cmd = ["docker", "run", "--rm", "--pull", "never", "--name", name, "--init", "--network", "none", "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
           "--tmpfs", "/tmp:mode=1777,size=512m", "--memory", "1g", "--pids-limit", "128", "--cpus", cpus(), "--log-driver", "none", "--user", "12001:12001"]
    for host, inside, mode in ((cap, "/cap", "ro"), (src, "/src", "ro"), (out, "/out", "rw")):
        if host:
            cmd += ["-v", f"{pathlib.Path(host).resolve().as_posix()}:{inside}:{mode}"]
    if cap:
        cmd += ["-e", "PYTHONPATH=/cap"]
        # Without SAFEPATH a console script puts /cap/bin, where any package may add files, ahead of /cap. Only an
        # installed tool has that folder; the reviewer's probes, which run the project from its own folder, do not.
        if (pathlib.Path(cap) / "bin").is_dir():
            cmd += ["-e", "PYTHONSAFEPATH=1"]
    if src:
        cmd += ["-w", "/src"]
    # The inner limit still applies when the runner itself is killed.
    cmd += [IMAGE, "timeout", "-k", "5", str(int(timeout) + 15), *argv]
    with tempfile.TemporaryFile() as out_f, tempfile.TemporaryFile() as err_f:
        p, deadline, note = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=out_f, stderr=err_f), time.monotonic() + timeout, ""
        try:
            while p.poll() is None:
                if time.monotonic() > deadline:
                    raise subprocess.TimeoutExpired(argv, timeout)
                if os.fstat(out_f.fileno()).st_size + os.fstat(err_f.fileno()).st_size > MAX_OUTPUT:
                    note = "\nStopped: too much output."
                    break
                time.sleep(0.05)
        finally:
            if p.poll() is None:    # stopping only the docker client would leave the container
                subprocess.run(["docker", "rm", "-f", name], capture_output=True)
                p.kill()
                p.wait()
        texts = []
        for f in (out_f, err_f):
            f.seek(0)
            texts.append(f.read(MAX_OUTPUT).decode("utf-8", "replace").replace("\r\n", "\n"))
    if p.returncode == 125 and subprocess.run([*cmd[:cmd.index(IMAGE)], IMAGE, "true"], capture_output=True).returncode:
        raise SandboxUnavailable(texts[1].strip()[:400])
    return subprocess.CompletedProcess(argv, 1 if note else p.returncode, texts[0], texts[1] + note)


def tree_digest(path):
    h = hashlib.sha256()
    for f in sorted(p for p in pathlib.Path(path).rglob("*") if p.is_symlink() or not p.is_dir()):
        content = b"link:" + os.readlink(f).encode() if f.is_symlink() else f.read_bytes()
        h.update(f.relative_to(path).as_posix().encode() + b"\0" + hashlib.sha256(content).digest())
    return h.hexdigest()


def fetch(url, limit=20_000_000):
    """GET with patience for a flaky network. HTTP errors are answers, so they are not retried."""
    req = urllib.request.Request(url, headers={"User-Agent": "capability-scout"})
    for wait in (1, 3, 9, None):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read(limit)
        except urllib.error.HTTPError:
            raise
        except OSError:
            if wait is None:
                raise
            time.sleep(wait)


def fetch_json(url):
    return json.loads(fetch(url))


def repository(url):
    """A link to a repository on a known forge, as the publisher declares it. Nothing shows the wheel was built from it."""
    u = urllib.parse.urlparse(str(url or ""))
    forge = u.scheme == "https" and u.hostname in ("github.com", "gitlab.com", "codeberg.org", "bitbucket.org")
    return url if forge and len([x for x in u.path.split("/") if x]) >= 2 else "unverified"


def pypi(name, version=None, sha256=None):
    """Release facts from the package index, for the wheel the sandbox can run: the one with this hash, when given."""
    d = fetch_json(f"https://pypi.org/pypi/{name}/{version + '/' if version else ''}json")
    info = d["info"]
    wheel = next((u for u in d["urls"] if u["packagetype"] == "bdist_wheel" and (
        u["filename"].endswith("-any.whl") or "manylinux" in u["filename"] and "x86_64" in u["filename"])
        and (sha256 is None or u["digests"]["sha256"] == sha256)), None)
    urls = {k.lower(): v for k, v in (info.get("project_urls") or {}).items()}
    declared = next((urls[k] for k in ("repository", "source", "source code", "github", "homepage") if k in urls), info.get("home_page"))
    # Every declared licence has to pass, so all of them are kept.
    declared_licences = [info["license_expression"]] if info.get("license_expression") else [
        c.rsplit(" :: ", 1)[1] for c in info.get("classifiers") or [] if c.startswith("License ::")]
    said = (info.get("license") or "").strip()
    if said and not info.get("license_expression") and (not declared_licences or len(said) <= 40 and "\n" not in said):
        declared_licences.append(said)      # a long text beside classifiers is the licence itself, not another name
    license_ = " AND ".join(sorted({{"MIT License": "MIT", "Expat license": "MIT"}.get(x, x) for x in declared_licences})) or "unknown"
    return {"id": name, "version": info["version"], "license": license_, "repository": repository(declared),
            "source": declared or f"https://pypi.org/project/{name}/", "declared_source": str(declared or "").startswith("https://"),
            "requires": [r for r in info.get("requires_dist") or [] if "extra ==" not in r],
            "yanked": bool(info.get("yanked")), "wheel": wheel and wheel["filename"], "url": wheel and wheel["url"],
            "sha256": wheel and wheel["digests"]["sha256"], "size": wheel and wheel["size"],
            "published": wheel and wheel["upload_time_iso_8601"]}


def policy(project):
    return json.loads((ROOT / "config/projects.json").read_text(encoding="utf-8"))[project]


def outside_scope(c, project):
    """What this capability asks for beyond the project's grant. Checked at screening and at every use."""
    p = policy(project)
    return [why for bad, why in (
        (c["data_class"] not in p["data_classes"], f"data class {c['data_class']} is not granted"),
        (not set(c["egress"]) <= set(p["egress"]), f"egress {c['egress']} is not granted"),
        (not set(c["credentials"]) <= set(p["credentials"]), f"credentials {c['credentials']} are not granted"),
        (c["cost_units"] > p["max_cost_units"], "over the project's cost limit")) if bad]


def release(spec):
    """Facts for one package as a need names it: by name, or locked by version and hash."""
    r = pypi(spec["pypi"], spec.get("version"), spec.get("sha256"))
    if "deps" in spec and not (spec.get("version") and spec.get("sha256")):
        raise Denied(f"{spec['pypi']} is not locked by version and hash")
    return r


def dependency(spec):
    if not (spec.get("version") and spec.get("sha256")):
        raise Denied(f"dependency {spec['pypi']} is not locked by version and hash")
    return release(spec)


def screen_release(c, need):
    if not c["wheel"]:      # also a changed hash, or a package that only ships source and would run its build script
        return ["no wheel for the sandbox platform with the locked hash"]
    age = datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(c["published"])
    return [why for bad, why in (
        (not all(x in need["licenses"] for x in c["license"].split(" AND ")), f"license {c['license']} is not allowed"),
        (c["yanked"], "release was yanked"),
        (c["size"] > need["max_mb"] * 1e6, "artifact too large"),
        (age.days < need["min_age_days"], f"released {age.days} days ago; cooling-off is {need['min_age_days']}"),
        (urllib.parse.urlparse(c["url"]).hostname != "files.pythonhosted.org", "unexpected artifact host")) if bad]


def screen(c, need, project):
    """Hard deterministic checks. Returns every reason to refuse. "deps" is the locked set of everything it needs;
    without it a package that needs anything is refused. Whether the set is exact is checked at install."""
    reasons = screen_release(c, need)
    if c.get("deps") is None:
        if c["requires"]:
            reasons.append(f"unreviewed dependencies: {c['requires']}")
    else:
        for d in [c, *c["deps"]]:
            who = "" if d is c else d["id"] + ": "
            if d is not c:
                reasons += [who + r for r in screen_release(d, need)]
            if not d["declared_source"]:
                reasons.append(who + "no source repository is declared")
    return reasons + outside_scope(c, project)


# Runs in the container. Wheels only, so nothing of the packages' own runs while they are installed.
INSTALL = """
import json, pathlib, re, shutil, subprocess, sys
root, locked = sys.argv[1], json.loads(sys.argv[2])
shutil.copytree("/src", "/tmp/w", ignore=shutil.ignore_patterns("tree"))
pip = [sys.executable, "-m", "pip", "install", "-q", "--no-index"]
def run(args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-400:])
if locked is not None:
    run([*pip, "--dry-run", "--ignore-installed", "--only-binary", ":all:", "--find-links", "/tmp/w", "--report", "/tmp/r.json", "/tmp/w/" + root])
    norm = lambda n: re.sub(r"[-_.]+", "-", n).lower()
    needed = {(norm(i["metadata"]["name"]), i["metadata"]["version"]) for i in json.load(open("/tmp/r.json"))["install"]}
    have = {(norm(n), v) for n, v in locked}
    if needed != have:
        sys.exit(f"the locked set is not what is needed: extra {sorted(have - needed)}, missing {sorted(needed - have)}")
# Each wheel goes into its own folder first, so what it really puts there (.data folders included) can be compared.
taken = {}
for i, wheel in enumerate(sorted(pathlib.Path("/tmp/w").glob("*.whl"))):
    target = pathlib.Path(f"/tmp/t/{i}")
    run([*pip, "--no-deps", "--no-compile", "--target", str(target), str(wheel)])
    names = set()
    for f in (p.relative_to(target) for p in target.rglob("*") if not p.is_dir()):
        top = f.parts[0].casefold()
        shared = len(f.parts) > 1 and top in ("bin", "share", "include", "etc", "man")     # folders several may add to
        module = top.split(".")[0]
        if f.suffix.casefold() == ".pth" or not shared and module in ("sitecustomize", "usercustomize"):
            sys.exit(f"{wheel.name} carries a file that runs when Python starts: {f}")
        # Python runs cached byte code instead of the source beside it, whatever the source says.
        if f.suffix.casefold() == ".pyc" or "__pycache__" in (x.casefold() for x in f.parts):
            sys.exit(f"{wheel.name} carries compiled byte code: {f}")
        # A shared folder stays a plain folder: neither a package itself nor a module of the same name beside it.
        folders = ("bin", "share", "include", "etc", "man")
        if shared and f.parts[1:] and f.parts[1].casefold().startswith("__init__.") or not shared and module in folders:
            sys.exit(f"{wheel.name} makes a module out of a shared folder: {f}")
        if not shared and module in sys.stdlib_module_names:
            sys.exit(f"{wheel.name} would replace the standard library's {module}")
        # app.py, app/ and App.so are one import name; in a shared folder only the same file clashes.
        names.add(f.as_posix().casefold() if shared else module)
    for n in names:
        if n in taken:
            sys.exit(f"{wheel.name} and {taken[n]} both supply {n}")
        taken[n] = wheel.name
    run(["cp", "-r", f"{target}/.", "/out/"])
"""




# CLI-Hub's catalogues (HKUDS/CLI-Anything, Apache-2.0). Read as data only: the `cli-hub` client is not used, because it
# runs the catalogue's own install command on this machine and reports usage to a third party unless told not to.
HUB = "https://raw.githubusercontent.com/HKUDS/CLI-Anything/main/"
HUB_FILES = ("registry.json", "public_registry.json")
MAX_MATCHES = 100       # a catalogue decides how much it says; we decide how much is shown
MCP_REGISTRY = "https://registry.modelcontextprotocol.io/v0/servers?"     # the official one; the same rules apply


def install_kind(command):
    """What a catalogue's install command would do. Only a named package can go on to the ordinary screen."""
    if not command:
        return "none"
    if re.search(r"[|&;<>`\n]|\$\(", command):
        return "shell"
    if "git+" in command:
        return "git-pinned" if re.search(r"@[0-9a-f]{40}(?![0-9a-f])", command) else "git-unpinned"
    # A name and perhaps a version. "user/repo" is a GitHub checkout to npm, and a file name is a local file to both.
    for kind, named in (("pypi", r"pip install [A-Za-z0-9][\w.-]*(==[\w.]+)?"),
                        ("npm", r"npm install (-g )?(@[A-Za-z0-9][\w.-]*/)?[A-Za-z0-9][\w.-]*(@[\w.-]+)?")):
        if re.fullmatch(named, command) and not command.endswith((".whl", ".tar.gz", ".tgz", ".zip")):
            return kind
    return "other"


def text(v, limit):
    """For anything a stranger wrote into a catalogue."""
    return "".join(ch for ch in str(v or "") if ch.isprintable())[:limit]


def mcp_servers(word):
    """First page of the official MCP registry for one word. A "remote" server means sending data to its owner."""
    raw = fetch(MCP_REGISTRY + urllib.parse.urlencode({"search": word, "version": "latest", "limit": 30}))
    found = []
    for s in (e["server"] for e in json.loads(raw)["servers"]):
        kinds = sorted({p["registryType"] if p.get("registryType") in ("pypi", "npm", "oci", "mcpb", "nuget") else "other"
                        for p in s.get("packages") or []}) or ["remote" if s.get("remotes") else "none"]
        found.append({"name": text(s.get("name"), 100), "about": text(s.get("description"), 160), "install": "+".join(kinds),
                      "catalogue": "mcp-registry"})
    return hashlib.sha256(raw).hexdigest(), found


def hub(words):
    """Catalogue entries matching any word. A listing is a lead, never proof: nothing here is installed or admitted."""
    words, found, revisions = [w.lower() for w in words if w], [], {}
    for name in HUB_FILES:
        raw = fetch(HUB + name)
        revisions[name] = hashlib.sha256(raw).hexdigest()
        for e in json.loads(raw)["clis"]:
            about = " ".join(str(e.get(k) or "") for k in ("name", "display_name", "category", "description")).lower()
            if any(w in about for w in words):
                found.append({"name": text(e.get("name"), 60), "about": text(e.get("description"), 160),
                              "install": install_kind(e.get("install_cmd")), "catalogue": name})
    for word in words:      # its search takes one word and matches names
        revisions["mcp:" + word], more = mcp_servers(word)
        found += [m for m in more[:MAX_MATCHES] if m not in found]
    return {"digests": revisions, "matches": found[:MAX_MATCHES], "omitted": max(0, len(found) - MAX_MATCHES)}


class Capabilities:
    def __init__(self, state, project, actor="capability-runtime"):
        self.dir = pathlib.Path(state) / "capabilities" / project
        self.dir.mkdir(parents=True, exist_ok=True)
        self.scope = Scope(project, actor)
        self.registry = Control(pathlib.Path(state) / "registry.sqlite")

    def _dir(self, c):
        return self.dir / c["id"] / c["version"]

    def status(self, cid, version):
        with self.registry.tx() as t:
            r = t.execute("SELECT status FROM capabilities WHERE project=? AND id=? AND revision=?",
                          (self.scope.project, cid, version)).fetchone()
        return r and r[0]

    def _move(self, c, target, proof):
        self.registry.transition(self.scope, c["id"], c["version"], target, json.dumps(proof, sort_keys=True))

    def search(self, tag):
        """Active capabilities of this project that serve a need."""
        out = []
        for cid, version, _ in self.registry.active(self.scope, 20):
            m = self.registry.manifest(self.scope, cid, version)
            if tag in (m["need"], *m["tags"]):
                out.append(m)
        return out

    def install(self, c):
        """Download exactly the reviewed bytes, then unpack them with no network."""
        d = self._dir(c)
        shutil.rmtree(d, ignore_errors=True)
        (d / "tree").mkdir(parents=True)
        for w in [c, *(c.get("deps") or [])]:
            if pathlib.PurePosixPath(w["wheel"]).name != w["wheel"] or "\\" in w["wheel"]:
                raise Denied("unsafe artifact name")
            data = fetch(w["url"], w["size"] + 1)
            if hashlib.sha256(data).hexdigest() != w["sha256"]:
                raise Denied(f"artifact digest of {w['id']} does not match the reviewed release")
            (d / w["wheel"]).write_bytes(data)
        locked = None if c.get("deps") is None else [[w["id"], w["version"]] for w in [c, *c["deps"]]]
        # Copy out of tmpfs so file modes survive bind mounts.
        r = sandbox(["python", "-c", INSTALL, c["wheel"], json.dumps(locked)], src=d, out=self._writable(d / "tree"))
        if r.returncode:
            raise Denied("isolated install failed: " + r.stderr[-400:])
        (d / "tree").chmod(0o755)
        return tree_digest(d / "tree")

    @staticmethod
    def _writable(p):
        p.chmod(0o777)      # the sandbox uid differs from ours on native Linux
        return p

    def score(self, argv, need, cap=None):
        """Recall on seeded defects and false alarms on clean files, one file per invocation.
        A need with "cases" is judged by them instead: see score_cases."""
        corpus = ROOT / need["corpus"]
        if "cases" in need:
            return self.score_cases(argv, need["cases"], corpus, cap)
        files = sorted(p.relative_to(corpus).as_posix() for p in corpus.rglob("*.py"))
        # One container per file, and the exit code is read here: nothing in the candidate's tree can report for it.
        codes, t = {}, time.monotonic()
        for f in files:
            with tempfile.TemporaryDirectory() as one:
                case = pathlib.Path(one) / "case.py"        # the file's own name would give the answer away
                case.write_bytes((corpus / f).read_bytes())
                case.chmod(0o644)
                pathlib.Path(one).chmod(0o755)
                codes[f] = sandbox([*argv, case.name], cap=cap, src=one).returncode
        ms = round((time.monotonic() - t) * 1000 / len(files))
        bad = [f for f in files if f.startswith("defects/")]
        return {"found": sum(codes[f] == 1 for f in bad), "defects": len(bad),
                "false_alarms": sum(codes[f] != 0 for f in files if f not in bad), "ms_per_file": ms}

    def score_cases(self, argv, cases, corpus, cap=None):
        """For tools that are not linters. Each case gives args and what must come out; "exit" other than 0 makes it a
        negative case. "file" names something the tool must write to /out. Another container reads it: this machine never
        opens what the tool made."""
        positives = sum(case.get("exit", 0) == 0 for case in cases)
        if not 0 < positives < len(cases):
            raise Denied("cases need at least one that must work and one that must be refused")
        if any(("file" in case or case.get("exit", 0) == 0) and not case.get("contains") for case in cases):
            raise Denied('a working or file case needs a non-empty "contains"')
        found = false_alarms = 0
        t = time.monotonic()
        for case in cases:
            want = case.get("exit", 0)
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as out:
                r = sandbox([*argv, *case["args"]], cap=cap, src=corpus, out=self._writable(pathlib.Path(out)))
                got = r.stdout
                if "file" in case:
                    # Same user as the tool, so a private file is readable; bounded, so a huge one costs nothing.
                    got = sandbox(["sh", "-c", '[ -f "$1" ] && [ ! -L "$1" ] && head -c 1000000 "$1"', "sh",
                                   "/out/" + pathlib.PurePosixPath(case["file"]).name], out=out).stdout
            ok = r.returncode == want and case.get("contains", "") in got
            found += ok and want == 0
            false_alarms += not ok and want != 0
        return {"found": found, "defects": positives, "false_alarms": false_alarms,
                "ms_per_file": round((time.monotonic() - t) * 1000 / len(cases))}

    def adopt(self, need):
        """Run the whole loop. Returns a report; activates at most one candidate."""
        incumbent = self.search(need["need"])
        if incumbent:
            return {"decision": "KEEP", "active": incumbent[0]}
        report = {"need": need["need"], "project": self.scope.project, "discovered": self.discover(need), "hub": self.hub(need),
                  "baseline": self.score(need["baseline"], need), "candidates": []}
        best, best_score = None, report["baseline"]
        for spec in need["candidates"]:
            try:
                found = release(spec)
                deps = {"deps": [dependency(x) for x in spec["deps"]]} if "deps" in spec else {}
            except Denied as e:
                report["candidates"].append({"id": spec["pypi"], "result": f"refused: {e}"})
                continue
            c = {**found, **deps, "argv": spec["argv"], "need": need["need"], "tags": need["tags"],
                 **{k: need[k] for k in ("data_class", "egress", "credentials", "cost_units")}}
            entry = {k: c.get(k) for k in ("id", "version", "license", "source", "repository", "sha256")}
            if deps:
                entry["deps"] = [{k: x.get(k) for k in ("id", "version", "license", "source", "repository", "sha256")} for x in c["deps"]]
            report["candidates"].append(entry)
            known = self.status(c["id"], c["version"])
            if known in ("active", "disabled", "revoked"):
                entry["result"] = "already decided: " + known
                continue
            if not known:           # otherwise continue an interrupted adoption
                self.registry.register(self.scope, c["id"], c["version"], c["source"], c["sha256"] or "none")
            reasons = screen(c, need, self.scope.project)
            if reasons:
                entry["result"] = "refused: " + "; ".join(reasons)
                self._move(c, "revoked", reasons)
                continue
            if known in (None, "cataloged"):
                self._move(c, "screened", entry.copy())
            try:
                c["tree"] = self.install(c)
            except Denied as e:
                entry["result"] = f"refused: {e}"
                self._move(c, "revoked", [str(e)])
                continue
            entry["score"] = s = self.score(c["argv"], need, self._dir(c) / "tree")
            self.registry.save_manifest(self.scope, c["id"], c["version"], c)
            if known != "tested":
                self._move(c, "tested", s)
            entry["result"] = "tested"
            # A tie keeps what is already there.
            # With cases, one refusal that did not happen is disqualifying, however bad the baseline is.
            allowed = 0 if "cases" in need else best_score["false_alarms"]
            if s["false_alarms"] <= allowed and s["found"] > best_score["found"]:
                best, best_score = c, s
        if best:
            self._move(best, "active", {"baseline": report["baseline"], "score": best_score})
        report.update(decision="ADOPT" if best else "KEEP", active=best and {k: best[k] for k in ("id", "version", "sha256")})
        return report

    def discover(self, need):
        """Alternatives on record. They are references, never installed from here."""
        q = urllib.parse.urlencode({"q": need["discover"], "sort": "stars", "per_page": 8})
        try:
            items = fetch_json("https://api.github.com/search/repositories?" + q)["items"]
        except (OSError, KeyError, ValueError) as e:
            return {"unavailable": type(e).__name__}
        return [{"repo": i["full_name"], "stars": i["stargazers_count"], "license": (i["license"] or {}).get("spdx_id"),
                 "pushed": i["pushed_at"][:10], "archived": i["archived"]} for i in items]

    def hub(self, need):
        if not need.get("hub"):
            return None
        try:
            return hub(need["hub"])
        except (OSError, KeyError, ValueError, TypeError, AttributeError, RecursionError, http.client.HTTPException) as e:
            return {"unavailable": type(e).__name__}

    def run(self, cid, src, args=(".",)):
        """Admission, then use. Anything not exactly what was tested is refused."""
        active = [r for r in self.registry.active(self.scope, 20) if r[0] == cid]
        if len(active) != 1:
            raise Denied(f"{cid} is not active in project {self.scope.project}")
        d = self.dir / cid / active[0][1]
        # The registry, not a file beside the artifact, says what was tested.
        m = self.registry.manifest(self.scope, cid, active[0][1])
        if m.get("kind") == "service":
            raise Denied(f"{cid} is a service, not a sandbox tool")
        if hashlib.sha256((d / m["wheel"]).read_bytes()).hexdigest() != m["sha256"] or tree_digest(d / "tree") != m["tree"]:
            raise Denied(f"{cid} differs from the tested artifact")
        excess = outside_scope(m, self.scope.project)
        if excess:
            raise Denied("; ".join(excess))
        self.registry.audit(self.scope, "use", {"id": cid, "version": m["version"]})
        return sandbox([*m["argv"], *args], cap=d / "tree", src=src)

    def retire(self, cid, target, reason):
        states = ("active", "disabled") if target == "revoked" else ("active",)
        with self.registry.tx() as t:
            rows = t.execute("SELECT revision,status FROM capabilities WHERE project=? AND id=?", (self.scope.project, cid)).fetchall()
        versions = [v for v, status in rows if status in states]
        for version in versions:        # a kill switch leaves no version running
            self.registry.transition(self.scope, cid, version, target, reason)
        if not versions:
            raise Denied(f"{cid} is not active")
        return ", ".join(versions)

    def export(self):
        """Lock entries that let another machine reproduce the active set."""
        out = []
        for cid, version, _ in self.registry.active(self.scope, 20):
            m = self.registry.manifest(self.scope, cid, version)
            if m.get("kind") == "service":      # admitted by its own consumer, not installable from the lock
                continue
            out.append({**{k: v for k, v in m.items() if k != "tree"}, "project": self.scope.project})
        return out

    def restore(self, c, need):
        """Install a locked capability here: same bytes, screened again, and it must still pass its test."""
        if c["project"] != self.scope.project:
            raise Denied("locked for another project")
        known = self.status(c["id"], c["version"])
        if known in ("active", "disabled", "revoked"):
            return known
        now = pypi(c["id"], c["version"], c["sha256"])
        changed = [k for k in ("sha256", "license", "wheel") if now[k] != c[k]]
        if c.get("deps") is not None:
            now["deps"] = [pypi(x["id"], x["version"], x["sha256"]) for x in c["deps"]]
            changed += [f"{x['id']} {k}" for x, y in zip(c["deps"], now["deps"], strict=True) for k in ("sha256", "license", "wheel") if y[k] != x[k]]
        reasons = [f"{k} differs from the lock" for k in changed] + screen({**c, **now}, need, self.scope.project)
        if reasons:
            raise Denied("; ".join(reasons))
        c = {k: v for k, v in c.items() if k != "project"}
        if not known:       # otherwise continue an interrupted restore
            self.registry.register(self.scope, c["id"], c["version"], c["source"], c["sha256"])
        if known in (None, "cataloged"):
            self._move(c, "screened", "locked release " + c["sha256"])
        c["tree"] = self.install(c)
        s, base = self.score(c["argv"], need, self._dir(c) / "tree"), self.score(need["baseline"], need)
        if s["false_alarms"] or s["found"] <= base["found"]:
            raise Denied(f"locked capability no longer beats the baseline: {s}")
        self.registry.save_manifest(self.scope, c["id"], c["version"], c)
        if known != "tested":
            self._move(c, "tested", s)
        self._move(c, "active", s)
        return "active"


LOCK = ROOT / "config/capabilities.lock.json"


def load_need(name):
    return json.loads((ROOT / f"config/needs/{name}.json").read_text(encoding="utf-8"))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("action", choices=["adopt", "restore", "run", "disable", "revoke", "report", "hub"])
    a.add_argument("name", nargs="?", help="need for adopt; a search word for hub (words are sent to the MCP registry as typed); capability id otherwise")
    a.add_argument("args", nargs="*")
    a.add_argument("--project", default="jarvis")
    a.add_argument("--state", default=str(ROOT / ".state"))
    a.add_argument("--src", default=str(ROOT))
    a = a.parse_args()
    if a.action == "hub":       # reads the catalogues and nothing else
        print(json.dumps(hub([a.name, *a.args]), indent=1))
        return
    caps = Capabilities(a.state, a.project)
    if a.action == "adopt":
        r = caps.adopt(load_need(a.name))
        print(json.dumps(r, indent=1))
        if r["decision"] == "ADOPT":
            LOCK.write_text(json.dumps(caps.export(), indent=1) + "\n", encoding="utf-8", newline="\n")
    elif a.action == "restore":
        for c in json.loads(LOCK.read_text(encoding="utf-8")):
            state = caps.restore(c, load_need(c["need"]))
            print(state, c["id"], c["version"])
            if state != "active":
                sys.exit(1)
    elif a.action == "run":
        r = caps.run(a.name, a.src, a.args or ["."])
        print(r.stdout + r.stderr, end="")
        sys.exit(r.returncode)
    elif a.action == "report":
        for r in caps.registry.report(caps.scope):
            print(json.dumps(dict(zip(("id", "version", "action", "detail", "at"), r, strict=True))))
    else:
        print(a.action, a.name, caps.retire(a.name, {"disable": "disabled", "revoke": "revoked"}[a.action], " ".join(a.args) or "operator request"))


if __name__ == "__main__":
    main()
