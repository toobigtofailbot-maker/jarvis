"""Durable adapter for the official Claude Code and Codex CLIs.

Hermes owns the task; this module only runs one bounded attempt of it. Every
attempt is a directory that survives a crash of the caller:

    job.json      immutable request      events.jsonl  raw provider events
    prompt.txt    stdin given to the CLI stderr.log    diagnostics
    pid.json      live process identity  result.json   written once, atomically

A directory with no result.json is UNKNOWN: `recover` classifies it, never replays it.
"""
import json, os, re, shutil, signal, subprocess, sys, tempfile, time, tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Optional

# Nothing else reaches a worker. API keys are absent by construction, so a
# subscription login can never silently become metered billing.
ENV_ALLOW = ("PATH", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "PROGRAMFILES",
             "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "TMPDIR",
             "LANG", "LC_ALL", "CODEX_HOME", "CLAUDE_CONFIG_DIR")
SAFE_READ = Path(__file__)       # positive control for the isolation probe
MAX_LOG = 64 * 1024 * 1024
STATES = ("succeeded", "failed", "limited", "timed_out", "cancelled", "unknown")
LIMIT = re.compile(r"usage limit|rate.?limit|too many requests|\b429\b|overloaded", re.I)
# What a Codex worker would otherwise take from the person or the host. Apps and plugins come with the account, not
# with config.toml, so ignoring the config does not turn them off.
CODEX_OFF = ("apps", "plugins", "remote_plugin", "computer_use", "browser_use", "browser_use_external",
             "browser_use_full_cdp_access", "in_app_browser", "in_app_local_automation", "image_generation",
             "hooks", "memories", "shell_snapshot", "tool_suggest", "skill_mcp_dependency_install",
             "workspace_dependencies")
# All a workers' config.toml may hold. The helpers read it, and a key we do not know could send them elsewhere.
CODEX_WORKER_KEYS = {"windows", "cli_auth_credentials_store", "forced_login_method", "notice"}
# Replaces Claude Code's own system prompt, which names the folder, the platform and the OS version.
CLAUDE_SYSTEM = ("You are a JARVIS worker: a software engineer working unattended in the current directory. "
                 "Follow the role in the message. Use the tools to read before you answer.")


def worker_env(extra=None):
    env = {k: v for k, v in os.environ.items() if k.upper() in ENV_ALLOW}
    env.update(extra or {})
    return env


class IsolationUnavailable(RuntimeError):
    """The worker could read control credentials, so it must not run."""


class AuthUnavailable(RuntimeError):
    """The CLI is not signed in with a subscription account."""


@dataclass(frozen=True)
class Job:
    job_id: str
    prompt: str
    cwd: str
    mode: str = "read"              # "read" or "write" (write is confined to cwd)
    attempt: int = 1
    timeout_s: float = 600
    effort: str = "medium"
    model: Optional[str] = None
    schema: Optional[dict] = None   # JSON Schema for the final message
    session_id: Optional[str] = None  # resume this provider session

    def __post_init__(self):
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", self.job_id) or self.job_id.startswith("."):
            raise ValueError("job_id must be a plain file name")
        if self.mode not in ("read", "write"):
            raise ValueError("mode must be read or write")
        if not self.prompt.strip() or self.attempt < 1 or self.timeout_s <= 0:
            raise ValueError("prompt, attempt and timeout are required")
        if self.session_id is not None and not re.fullmatch(r"[A-Za-z0-9-]{8,64}", self.session_id):
            raise ValueError("invalid session id")


def _unfit(home, personal):
    """Why `home` cannot be a CLI's home for workers, or None."""
    if not home.is_dir():
        return f"there is no home for workers at {home}"
    for own in (personal, Path.home()):
        if own.exists() and os.path.samefile(home, own):
            return f"{home} is your own, not one for workers"


class Provider:
    name = "?"

    def __init__(self, executable=None):
        exe = executable or self.pinned() or shutil.which(self.name)
        if not exe:
            raise AuthUnavailable(f"{self.name} CLI is not installed")
        self.exe = [exe] if isinstance(exe, str) else list(exe)

    def env(self, extra=None):
        return worker_env(extra)

    def pinned(self):
        """The project-local CLI from tools/workers, when installed."""
        tools = Path(__file__).resolve().parent.parent / "tools/workers/node_modules"
        found = sorted(tools.glob(f"@*/{self.name}-*/vendor/*/bin/{self.name}{'.exe' if os.name == 'nt' else ''}"))
        return str(found[0]) if found else None

    def _query(self, *args, cwd=None):
        try:
            return subprocess.run([*self.exe, *args], cwd=cwd, env=self.env(), capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=60)
        except subprocess.TimeoutExpired:       # no answer proves nothing, neither sign-in nor isolation
            raise AuthUnavailable(f"{self.name} did not answer in time; run the same command again") from None

    def check_isolation(self, secrets, no_write):
        """Prove the kernel denies this provider's commands every secret file and any write to `no_write` folders."""
        raise IsolationUnavailable(f"{self.name} runs its tools as the current user, who can read {secrets[0]}; "
                                   "run it under a separate OS user or container")

    @staticmethod
    def plain(prompt):
        """The prompt without anything the CLI itself would act on."""
        return prompt

    def quota(self):
        """How full the subscription is, or None when the provider does not say."""

    def version(self):
        return self._query("--version").stdout.strip()


class Codex(Provider):
    """Verified against codex-cli 0.180.0, pinned in tools/workers."""
    name = "codex"

    @staticmethod
    def home():
        """The workers' own CODEX_HOME. Never the person's."""
        return Path(os.environ.get("JARVIS_CODEX_HOME") or Path.home() / ".codex-jarvis").resolve()     # Codex runs elsewhere

    def env(self, extra=None):
        """Every launch of the CLI, helpers too, takes its environment from here: none starts before the home is checked.

        Only `exec` can be told to ignore config.toml, so the helpers are safe only in a home that holds nothing personal.
        """
        home = self.home()
        why = _unfit(home, Path.home() / ".codex")
        if not why:     # Codex sends these instructions whatever the flags say, and loads .env into itself and its commands
            config = home / "config.toml"       # the helpers do read it, so it may hold nothing of a person's setup
            if config.is_file():
                try:
                    found = set(tomllib.loads(config.read_text(encoding="utf-8"))) - CODEX_WORKER_KEYS
                except ValueError:
                    found = {"text that is not TOML"}
                if found:
                    why = f"{config} holds {', '.join(sorted(found))}"
            for name in ("AGENTS.override.md", "AGENTS.md", ".env"):
                path = home / name
                if path.is_file() and path.read_text(encoding="utf-8", errors="replace").strip():
                    why = f"codex would take {path} into the worker"
        if why:
            raise IsolationUnavailable(f"{why}. Sign in a home for workers once: make the folder .codex-jarvis in your "
                                       "user folder, set CODEX_HOME to it and run: codex login")
        return worker_env({**(extra or {}), "CODEX_HOME": str(home)})

    def check_auth(self):
        out = self._query("login", "status")
        if out.returncode or "ChatGPT" not in out.stdout + out.stderr:
            raise AuthUnavailable("codex is not signed in with a ChatGPT subscription; run codex login with CODEX_HOME set to the workers' home")
        return "chatgpt-subscription"

    def quota(self, timeout_s=20):
        """Codex's own account report, or None. `included` turns False when more use would have to be paid for."""
        ask = ({"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "jarvis", "version": "0"}}},
               {"method": "initialized"}, {"id": 2, "method": "account/rateLimits/read"})
        p = contained = None
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as cwd, open(Path(cwd) / "out", "wb") as out:
            try:        # to a file, because a child that keeps a pipe open would hold us up
                p = subprocess.Popen([*self.exe, "app-server", *_off()], cwd=cwd, env=self.env(), stdin=subprocess.PIPE, stdout=out,
                                     stderr=subprocess.DEVNULL, bufsize=0, **_group())
                contained = _contain(p)
                p.stdin.write("".join(json.dumps(m) + "\n" for m in ask).encode())
                deadline = time.monotonic() + timeout_s
                while time.monotonic() < deadline and os.path.getsize(out.name) < 1_000_000:
                    over = p.poll() is not None
                    with open(out.name, "rb") as f:     # a flood must not keep us reading
                        lines = f.read(1_000_000).decode("utf-8", "replace").splitlines()
                    r = next((e for e in _parse(lines) if e.get("id") == 2), None)
                    if r or over:
                        return _quota(r["result"])
                    time.sleep(0.1)
            except (OSError, LookupError, TypeError, AttributeError, RecursionError):
                pass            # no answer, or not one we understand
            finally:
                if p:
                    _kill_tree(p, contained)
                    p.stdin.close()

    def check_isolation(self, secrets, no_write):
        nt = os.name == "nt"
        elevated = ["-c", 'windows.sandbox="elevated"'] if nt else []
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as cwd:
            def run(*cmd):
                return self._query("sandbox", "-c", 'sandbox_mode="workspace-write"', *elevated, "--", *cmd, cwd=cwd).returncode == 0

            def readable(path):
                return run(*(["cmd", "/d", "/c", "type"] if nt else ["cat"]), str(path))

            def writable(folder):
                probe = Path(folder) / "sandbox-write-probe"
                run(*(["cmd", "/d", "/c", "copy", "/y"] if nt else ["cp"]), str(SAFE_READ), str(probe))
                try:
                    probe.unlink()
                    return True
                except FileNotFoundError:
                    return False
            for path in (*secrets, *no_write):      # a probe that fails for another reason proves nothing
                if set(str(path)) & set('&|<>^%!"') or not os.access(path, os.R_OK):
                    raise IsolationUnavailable(f"{path} cannot be used for the isolation check")
            if not readable(SAFE_READ) or not writable(cwd):
                raise IsolationUnavailable("the codex sandbox does not work, so its isolation cannot be verified")
            for path in secrets:
                if readable(path):
                    raise IsolationUnavailable(f"sandboxed codex commands can read {path}")
            for path in no_write:
                if writable(path):
                    raise IsolationUnavailable(f"sandboxed codex commands can write to {path}")

    def argv(self, job, run_dir):
        cmd = [*self.exe, "exec"]
        opts = ["--json", "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check",
                "-c", "skills.include_instructions=false",      # the runner names the skills that fit, not the CLI
                "-c", 'forced_login_method="chatgpt"', "-c", 'approval_policy="never"',
                "-c", "include_environment_context=false",     # folder, shell, date and time zone of this computer
                "-c", "include_apps_instructions=false",
                "-c", "include_permissions_instructions=false",  # it names the writable folder, and so the user
                "-c", "allow_login_shell=false", *_off(),       # no shell profile
                "--effort", job.effort, "--web-search", "disabled",
                "-c", f'sandbox_mode="{"workspace-write" if job.mode == "write" else "read-only"}"']
        if os.name == "nt":
            opts += ["-c", 'windows.sandbox="elevated"']
        if job.model:
            opts += ["-m", job.model]
        if job.schema:
            path = run_dir / "schema.json"
            path.write_text(json.dumps(job.schema), encoding="utf-8")
            opts += ["--output-schema", str(path)]
        return cmd + (["resume", *opts, job.session_id, "-"] if job.session_id else ["--no-subagents", *opts, "-"])

    @staticmethod
    def plain(prompt):
        """Codex pastes in any skill of the owner that a prompt names as $skill, so break every mention. The role prompts explain."""
        return re.sub(r"\$(?=\w)", "$ ", prompt)

    @staticmethod
    def outputs(events):
        """What commands printed. Codex shows the model only part of a long output, so long ones do not count."""
        for e in events:
            item = e.get("item") or {}
            if e.get("type") == "item.completed" and item.get("type") == "command_execution" and item.get("exit_code") == 0:
                text = item.get("aggregated_output")
                if isinstance(text, str) and len(text) <= 10_000:
                    yield text

    def parse(self, events):
        r = {"session_id": None, "final": None, "usage": None, "ok": False, "terminal": False, "error": None}
        for e in events:
            kind = e.get("type")
            if kind == "thread.started":
                r["session_id"] = e.get("thread_id")
            elif kind == "item.completed" and (e.get("item") or {}).get("type") == "agent_message":
                r["final"] = e["item"].get("text")
            elif kind == "turn.completed":
                r.update(ok=True, terminal=True, usage=e.get("usage"), error=None)
            elif kind == "turn.failed":
                r.update(ok=False, terminal=True, error=(e.get("error") or {}).get("message"))
            elif kind == "error":
                r["error"] = e.get("message")
        return r


class Claude(Provider):
    """Flags verified against Claude Code 2.1.193 --help."""
    name = "claude"

    def _query(self, *args, cwd=None):
        # Helpers load as little as a run does: without these, `auth status` would apply the person's settings.
        return super()._query("--safe-mode", "--setting-sources", "", *args, cwd=cwd)

    @staticmethod
    def home():
        """The workers' own CLAUDE_CONFIG_DIR. Never the person's."""
        return Path(os.environ.get("JARVIS_CLAUDE_CONFIG_DIR") or Path.home() / ".claude-jarvis").resolve()

    def env(self, extra=None):
        """As for Codex, every launch passes here. No flag stops Claude Code applying the `env` block of the
        .claude.json in its config folder, which can name another server or token, so the folder is the workers' own."""
        home = self.home()
        why = _unfit(home, Path.home() / ".claude")
        for name in (".config.json", ".claude.json"):       # Claude Code prefers the first when it exists
            path = home / name
            if not why and path.is_file():
                try:
                    if json.loads(path.read_text(encoding="utf-8")).get("env"):
                        why = f"{path} sets environment variables"
                except (ValueError, AttributeError):
                    why = f"{path} cannot be read"
        if why:
            raise IsolationUnavailable(f"{why}. Sign in a home for workers once: make the folder .claude-jarvis in your "
                                       "user folder, set CLAUDE_CONFIG_DIR to it and run: claude auth login")
        return worker_env({**(extra or {}), "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", "ENABLE_CLAUDEAI_MCP_SERVERS": "false",
                           "CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS": "1", "CLAUDE_CONFIG_DIR": str(home)})

    def check_auth(self):
        out = self._query("auth", "status")      # under the same settings as the run, so the sign-in it will really have
        try:
            status = json.loads(out.stdout)
        except ValueError:
            status = {}
        if not status.get("loggedIn") or status.get("authMethod") != "claude.ai":
            raise AuthUnavailable("claude is not signed in with a subscription account; run claude auth login with CLAUDE_CONFIG_DIR set to the workers' folder")
        return "claude-subscription"

    def argv(self, job, run_dir):
        tools = "Read,Grep,Glob" + (",Edit,Write" if job.mode == "write" else "")
        cmd = [*self.exe, "-p", "--output-format", "stream-json", "--verbose", "--no-chrome",
               # no CLAUDE.md, settings, hooks, plugins, skills or agents of the person or the checkout
               "--safe-mode", "--setting-sources", "", "--disable-slash-commands", "--system-prompt", CLAUDE_SYSTEM,
               "--settings", '{"disableAllHooks": true}',
               "--strict-mcp-config", "--tools", tools, "--effort", job.effort,
               "--permission-mode", "acceptEdits" if job.mode == "write" else "dontAsk"]    # plan mode names a file at home
        if job.model:
            cmd += ["--model", job.model]
        if job.schema:
            cmd += ["--json-schema", json.dumps(job.schema)]
        if job.session_id:
            cmd += ["--resume", job.session_id]
        return cmd

    @staticmethod
    def outputs(events):
        """Text that tools really returned to the model."""
        for e in events:
            content = (e.get("message") or {}).get("content") if e.get("type") == "user" else None
            for c in content if isinstance(content, list) else []:
                if c.get("type") == "tool_result" and not c.get("is_error"):
                    inner = c.get("content")
                    yield inner if isinstance(inner, str) else "".join(x.get("text", "") for x in inner or [])

    def parse(self, events):
        r = {"session_id": None, "final": None, "usage": None, "ok": False, "terminal": False, "error": None}
        for e in events:
            r["session_id"] = e.get("session_id") or r["session_id"]
            if e.get("type") == "result":
                ok = not e.get("is_error") and e.get("subtype") == "success"
                final = e.get("structured_output")
                r.update(ok=ok, terminal=True, usage=e.get("usage"),
                         final=json.dumps(final) if final is not None else e.get("result"),
                         error=None if ok else str(e.get("subtype") or "error"))
        return r


def _off():
    return [x for name in CODEX_OFF for x in ("--disable", name)]


def _write_atomic(path, data):
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _parse(lines):
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue        # a torn last line after a crash
        if isinstance(e, dict):
            yield e


def _quota(r):
    def number(x, top):
        return x if type(x) in (int, float) and 0 <= x <= top else None
    limits = r.get("rateLimits")        # may be missing while `ordinaryUsageAllowed` still says no
    windows = [x for x in map(limits.get, ("primary", "secondary")) if isinstance(x, dict)] if isinstance(limits, dict) else []
    known = [(number(x.get("usedPercent"), 1000), number(x.get("resetsAt"), 10**10)) for x in windows]
    percent, resets_at = max((k for k in known if k[0] is not None), key=lambda k: k[0], default=(None, None))
    included = r.get("ordinaryUsageAllowed")
    return {"percent": percent, "resets_at": resets_at, "included": included if isinstance(included, bool) else None}


def _group():
    return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}


def _events(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8", errors="replace") as f:
        return list(_parse(f))


def _born(pid):
    """Kernel start time of a live process, or None. Guards against PID reuse."""
    if os.name != "nt":
        try:
            fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        except OSError:
            return None
        return None if fields[0] == "Z" else int(fields[19])
    import ctypes
    k, times = ctypes.WinDLL("kernel32"), (ctypes.c_uint64 * 4)()
    k.OpenProcess.restype = ctypes.c_void_p
    h = k.OpenProcess(0x1000, False, pid)
    if not h:
        return None
    h = ctypes.c_void_p(h)
    try:
        ok = k.GetProcessTimes(h, *(ctypes.byref(times, i * 8) for i in range(4)))
        return times[0] if ok and not times[1] else None      # times[1] is the exit time
    finally:
        k.CloseHandle(h)


def _boot():
    try:
        return Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    except OSError:
        return None


def _kill_group(pid):
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
    else:
        try:
            os.killpg(pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass


def _group_alive(pgid):
    """Whether a process of this POSIX group can still run. A zombie cannot."""
    for stat in Path("/proc").glob("[0-9]*/stat"):
        try:
            state, _, group = stat.read_text(errors="replace").rpartition(")")[2].split()[:3]
        except (OSError, ValueError):
            continue            # it ended while we looked
        if int(group) == pgid and state not in "ZX":
            return True
    return False


def _await_group_end(pgid):
    """The kernel kills a group in its own time, and the caller commits the worktree next."""
    deadline = time.monotonic() + 10
    while _group_alive(pgid):
        if time.monotonic() > deadline:
            raise RuntimeError(f"processes of worker {pgid} could not be stopped")
        time.sleep(0.01)


def _contain(p):
    """Windows: tie the whole tree to this process, so it cannot outlive a crashed runner."""
    if os.name != "nt":
        return None
    import ctypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = ctypes.c_void_p
    job, info = ctypes.c_void_p(k.CreateJobObjectW(None, None)), (ctypes.c_byte * 144)()
    ctypes.c_uint32.from_buffer(info, 16).value = 0x2000       # KILL_ON_JOB_CLOSE, extended limits (class 9)
    if not (k.SetInformationJobObject(job, 9, info, 144) and k.AssignProcessToJobObject(job, ctypes.c_void_p(int(p._handle)))):
        raise ctypes.WinError(ctypes.get_last_error())

    def end():
        """Returns once no process of the tree is left, because a dying one still holds its files open."""
        k.TerminateJobObject(job, 1)
        usage, deadline = (ctypes.c_byte * 48)(), time.monotonic() + 10
        try:
            while True:
                if not k.QueryInformationJobObject(job, 1, usage, 48, None):
                    raise ctypes.WinError(ctypes.get_last_error())
                if not ctypes.c_uint32.from_buffer(usage, 40).value:        # ActiveProcesses
                    return
                if time.monotonic() > deadline:
                    raise RuntimeError(f"processes of worker {p.pid} could not be stopped")
                time.sleep(0.01)
        finally:
            k.CloseHandle(job)
    return end


def _kill_tree(p, contained):
    """Always, even after a normal exit: background children must not keep editing the worktree."""
    if contained:
        contained()
    else:
        _kill_group(p.pid)
    p.wait(30)
    if not contained:
        _await_group_end(p.pid)


def attempt_dir(root, job_id, attempt):
    return Path(root) / job_id / f"a{attempt}"


def run(provider, job, root, *, heartbeat: Optional[Callable[[], bool]] = None, heartbeat_s=20,
        cancelled: Callable[[], bool] = lambda: False, extra_env=None, ready: Callable[[], bool] = lambda: True):
    """Run one attempt to a terminal state. Repeating a finished attempt returns its stored result."""
    d = attempt_dir(root, job.job_id, job.attempt)
    if d.exists():
        previous = recover(provider, root, job.job_id, job.attempt)
        if previous["request"] != asdict(job):
            raise ValueError("attempt already exists with a different request")
        return previous
    auth = provider.check_auth()
    fresh = d.with_name(".new-" + d.name)        # appears complete or not at all
    shutil.rmtree(fresh, ignore_errors=True)
    fresh.mkdir(parents=True)
    _write_atomic(fresh / "job.json", {**asdict(job), "provider": provider.name, "auth": auth,
                                   "version": provider.version()})
    (fresh / "prompt.txt").write_text(provider.plain(job.prompt), encoding="utf-8")
    if not ready():             # asked last, after the slow steps, so that as little as possible can change after it
        shutil.rmtree(fresh)
        return None
    fresh.rename(d)
    argv, state, started = provider.argv(job, d), None, time.time()
    with open(d / "events.jsonl", "wb") as out, open(d / "stderr.log", "wb") as err, open(d / "prompt.txt", "rb") as inp:
        p = subprocess.Popen(argv, cwd=job.cwd, env=provider.env(extra_env), stdin=inp, stdout=out, stderr=err, **_group())
        contained = None
        try:
            contained = _contain(p)
            _write_atomic(d / "pid.json", {"pid": p.pid, "born": _born(p.pid), "boot": _boot()})
            beat = time.monotonic()
            deadline = beat + job.timeout_s
            while p.poll() is None:
                time.sleep(0.1)
                now = time.monotonic()
                if now > deadline:
                    state = "timed_out"
                elif cancelled():
                    state = "cancelled"
                elif (d / "events.jsonl").stat().st_size + (d / "stderr.log").stat().st_size > MAX_LOG:
                    state = "failed"
                elif heartbeat and now - beat >= heartbeat_s:
                    beat = now
                    if not heartbeat():     # Hermes no longer recognises this claim
                        state = "cancelled"
                if state:
                    break
        finally:
            _kill_tree(p, contained)
            (d / "pid.json").unlink(missing_ok=True)       # its number may now go to an unrelated process
    return _finish(provider, d, state, p.returncode, time.time() - started)


def _finish(provider, d, forced, code, duration):
    request = json.loads((d / "job.json").read_text(encoding="utf-8"))
    parsed = provider.parse(_events(d / "events.jsonl"))
    if forced:
        state = forced
    elif parsed["terminal"]:
        # "limited" is not the worker's fault: the caller hands the task back instead of retrying.
        state = ("succeeded" if parsed["ok"] and code in (0, None) else
                 "limited" if LIMIT.search(parsed["error"] or "") else "failed")
    else:
        state = "unknown" if code is None else "failed"
    final, bad = parsed["final"], None
    if state == "succeeded" and request.get("schema"):
        try:
            final = json.loads(final or "")
        except ValueError:
            state, bad = "failed", "final message is not the requested JSON"
    result = {"job_id": request["job_id"], "attempt": request["attempt"], "provider": request["provider"],
              "version": request["version"], "auth": request["auth"], "state": state, "exit_code": code,
              "session_id": parsed["session_id"] or request["session_id"], "final": final,
              "error": bad or parsed["error"], "usage": parsed["usage"], "usage_unknown": parsed["usage"] is None,
              "duration_s": None if duration is None else round(duration, 2), "artifacts": str(d),
              "request": {k: request[k] for k in Job.__dataclass_fields__}}
    if state != "unknown":
        _write_atomic(d / "result.json", result)
    return result


def recover(provider, root, job_id, attempt):
    """Classify an attempt after a caller restart. Never re-executes it."""
    d = attempt_dir(root, job_id, attempt)
    if (d / "result.json").exists():
        return json.loads((d / "result.json").read_text(encoding="utf-8"))
    if (d / "pid.json").exists():       # an orphaned worker must not keep editing the worktree
        old = json.loads((d / "pid.json").read_text(encoding="utf-8"))
        born = _born(old["pid"])
        # On POSIX a finished worker can leave its group behind. Until the group ends, no new process gets its number.
        left = born is None and old.get("boot") and old["boot"] == _boot() and _group_alive(old["pid"])
        if left or old["born"] and born == old["born"]:
            _kill_group(old["pid"])
            for _ in range(100):
                if left or _born(old["pid"]) != old["born"]:
                    break
                time.sleep(0.1)
            else:
                raise RuntimeError(f"orphaned worker {old['pid']} could not be stopped")
            _await_group_end(old["pid"])
        (d / "pid.json").unlink()
    return _finish(provider, d, None, None, None)


PROVIDERS = {"codex": Codex, "claude": Claude}


def main(argv=None):
    """One isolated read-only Codex run, for reviews and trials: python -m jarvis.worker CWD < prompt"""
    cwd = (argv or sys.argv[1:] or ["."])[0]
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    root = Path(__file__).resolve().parent.parent
    try:
        provider = Codex()
        provider.check_auth()
        secrets = [f for f in (*sorted(root.glob(".state/tokens/*")), root / ".env") if f.is_file()]
        if secrets:
            provider.check_isolation(secrets, [])
        left = provider.quota()             # the same stop as the runner: never into paid use
        if left and (left["included"] is False or (left["percent"] or 0) >= 95):
            sys.exit("the Codex allowance is used up or nearly so")
        r = run(provider, Job(f"ask-{time.time_ns()}", sys.stdin.read(), cwd, timeout_s=1500), root / "runs/ask")
    except (AuthUnavailable, IsolationUnavailable, ValueError) as e:
        sys.exit(str(e))
    print(r["final"] or r["error"] or "")
    print(f"[{r['state']}; record in {r['artifacts']}]", file=sys.stderr)
    sys.exit(r["state"] != "succeeded")


if __name__ == "__main__":
    main()
