"""Run every deterministic suite in parallel and write an evidence file bound to the exact head.

python scripts/verify.py [unit] [native] [isolation] [e2e] [capability]     default: all (needs Docker)
"""
import concurrent.futures as cf, datetime, json, os, pathlib, platform, re, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
E2E = ("137", "2456", "089")        # three networks each; a default Docker host has about 30 in all
NATIVE = ("DefectReproduction", "Ingress", "Crash", "Authority", "Lifecycle", "Memory")


def suites(chosen):
    py = sys.executable
    if "unit" in chosen:
        for f in sorted((ROOT / "tests").glob("test_*.py")):
            yield f"unit:{f.stem}", [py, "-m", "unittest", f"tests.{f.stem}"]
    if "native" in chosen:
        for c in NATIVE:
            yield f"native:{c}", [
                "docker", "run", "--rm", "--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                "--tmpfs", "/tmp:mode=1777", "-v", f"{ROOT.as_posix()}/jarvis:/opt/jarvis/jarvis:ro",
                "-v", f"{ROOT.as_posix()}/tests:/opt/jarvis/tests:ro", f"jarvis-hermes:{os.environ.get('JARVIS_TAG', 'dev')}",
                "python", "-W", "ignore", "tests/native/test_native.py", c]
    if "isolation" in chosen:
        yield "isolation", [py, "tests/isolation/test_isolation.py"]
    if "e2e" in chosen:
        # Each shard brings up its own stack. Unlisted tests would be missed, so the pattern is per leading digit.
        for shard in E2E:
            yield f"e2e:scripted-worker {shard}", [py, "tests/e2e/test_objective.py", *(f"-ktest_{n}_" for n in shard)]
    if "capability" in chosen:
        yield "capability", [py, "tests/e2e/test_capability.py"]


def prepare(chosen):
    """The stacks run the code baked into their images, so build them from this checkout first. Under its own tag, which
    leaves the images of a running runtime alone."""
    if {"native", "isolation", "e2e"} & set(chosen):
        os.environ.setdefault("JARVIS_TAG", "verify")
        if subprocess.run([sys.executable, str(ROOT / "scripts/stack.py"), "build"]).returncode:
            sys.exit("the images could not be built from this checkout, so nothing was verified")


def execute(item):
    name, cmd = item
    t = time.time()
    r = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                       errors="replace", env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    # The last summary is the suite's own; earlier ones can be nested logs.
    ran = re.findall(r"^Ran (\d+) tests? in", r.stdout, re.M)
    skipped = re.findall(r"^OK \(skipped=(\d+)\)", r.stdout, re.M)
    count = int(ran[-1]) if ran else 0
    return {"suite": name, "passed": r.returncode == 0 and count > 0, "tests": count,
            "skipped": int(skipped[-1]) if skipped else 0, "seconds": round(time.time() - t, 1),
            "evidence": re.findall(r"\[evidence\] (.*)", r.stdout)}, r.stdout


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def main():
    sys.stdout.reconfigure(errors="replace")       # a failure log may hold what this console cannot show
    chosen = sys.argv[1:] or ["unit", "native", "isolation", "e2e", "capability"]
    prepare(chosen)
    with cf.ThreadPoolExecutor(12) as p:
        done = list(p.map(execute, suites(chosen)))
    report = {"head": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain")),
              "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
              "platform": platform.platform(), "python": platform.python_version(), "suites": [d[0] for d in done]}
    out = ROOT / "runs/verification.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    for info, log in done:
        print(f"{'ok  ' if info['passed'] else 'FAIL'} {info['suite']:28} {info['tests']:3} tests, "
              f"{info['skipped']} skipped, {info['seconds']}s", *(f"\n       {e}" for e in info["evidence"]))
        if not info["passed"]:
            print(log[-6000:])
    print(f"head {report['head'][:12]}{' (dirty)' if report['dirty'] else ''}")
    sys.exit(not (done and all(d[0]["passed"] for d in done)))


if __name__ == "__main__":
    main()
