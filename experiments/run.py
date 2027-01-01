"""Run the offline optimiser evaluations: python experiments/run.py (needs Docker and GitHub)."""
import json, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "evidence/jarvis-002/experiments"
IMAGE = "python:3.14-slim@sha256:9aaa474097d094040649f2162a627c0049b408f52138d980916788d80f04802f"
TOOLS = {   # commit first: the secret scan mistakes a commit id that follows the word "token" for a credential
    "tokeneconomizer": ("7cdeb264383e9600445b1d86a6d5a4304a540ead", "https://github.com/microsoft/TokenEconomizer"),
    "skillopt": ("db2f42741334c0c045e46323be31c9e877d72722", "https://github.com/microsoft/SkillOpt")}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["docker", "pull", "-q", IMAGE], check=True, stdout=subprocess.DEVNULL)
    for name, (commit, url) in TOOLS.items():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            for a in (["init", "-q"], ["fetch", "-q", "--depth", "1", url, commit], ["checkout", "-q", "FETCH_HEAD"]):
                subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *a], cwd=tmp, check=True)
            pathlib.Path(tmp).chmod(0o755)
            r = subprocess.run(["docker", "run", "--rm", "--network", "none", "--read-only", "--cap-drop", "ALL", "--security-opt",
                                "no-new-privileges", "--user", "12001:12001", "--tmpfs", "/tmp:mode=1777", "-e", "HOME=/tmp", "-e", "PYTHONPATH=/tool",
                                "-e", "PYTHONDONTWRITEBYTECODE=1", "-v", f"{pathlib.Path(tmp).as_posix()}:/tool:ro", "-v", f"{HERE.as_posix()}:/fixture:ro", IMAGE,
                                "python", f"/fixture/{name}_fixture.py"], capture_output=True, text=True, timeout=120)
        if r.returncode:
            sys.exit(f"{name} failed:\n{r.stderr[-3000:]}")
        result = {"commit": commit, "tool": name, "source": url, "model_calls": 0, **json.loads(r.stdout)}
        (OUT / f"{name}.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
