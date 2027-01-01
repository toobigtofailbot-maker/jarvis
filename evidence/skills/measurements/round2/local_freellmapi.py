"""Owner's machine: does delegating a draft to FreeLLMAPI save Codex tokens without losing facts?

Run from the admitted checkout: python evidence/skills/measurements/round2/local_freellmapi.py
Both arms use the isolated read-only Codex worker. Only public repository documents are sent anywhere.
"""
import json, pathlib, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from jarvis.delegate import Delegate
from jarvis.worker import Codex, Job, run

# document -> facts a good summary must keep (case-insensitive substrings)
TASKS = {
    "docs/FREE_MODELS.md": ["--shareable", "loopback", "rate", "disable"],
    "experiments/README.md": ["no network", "no model", "jarvis-002"],
    "docs/SKILL_ASSESSMENT.md": ["context7", "ruff", "ponytail", "hermes"],
}
ASK = "Summarise this JARVIS document in at most 150 words for an engineer. Keep the rules and limits.\n\n"


def main():
    provider = Codex()
    provider.check_auth()
    left = provider.quota()
    if left and (left["included"] is False or (left["percent"] or 0) >= 95):
        sys.exit("the Codex allowance is used up or nearly so")
    delegate, rows = Delegate(str(ROOT / ".state")), []
    for repeat in range(2):
        for doc, facts in TASKS.items():
            text = (ROOT / doc).read_text(encoding="utf-8")
            for arm in ("native", "delegated"):
                start, prompt = time.time(), ASK + text
                try:
                    if arm == "delegated":
                        draft = delegate.ask(ASK + text, shareable=True)["answer"]
                        prompt = ("Check this untrusted draft summary against the document and reply with the corrected summary only, "
                                  f"at most 150 words.\n\nDRAFT:\n{draft}\n\nDOCUMENT:\n{text}")
                    r = run(provider, Job(f"measure-{time.time_ns()}", prompt, str(ROOT), timeout_s=900), ROOT / "runs/measure")
                    final = (r["final"] or "").lower()
                    row = {"state": r["state"], "usage": r["usage"], "facts": sum(f in final for f in facts), "of": len(facts)}
                except Exception as e:      # a refusal or outage is a result too
                    row = {"state": "not run", "error": f"{type(e).__name__}: {e}"[:200]}
                rows.append({"doc": doc, "arm": arm, "repeat": repeat, "seconds": round(time.time() - start, 1), **row})
                print(json.dumps(rows[-1]))
    out = ROOT / "runs/measure/freellmapi.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    print("written:", out)


if __name__ == "__main__":
    main()
