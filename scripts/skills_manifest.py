"""Record which engineering skills are really on this machine: python scripts/skills_manifest.py

Writes config/engineering_capabilities.json from files on disk, never from an inventory.
"""
import datetime, hashlib, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOSTS = {"claude-code": pathlib.Path.home() / ".claude/skills", "codex": pathlib.Path.home() / ".codex/skills"}
WANTED = {
    "engineering": "wp-predraft-inspector wp-minimum-test-plan wp-one-shot-review wp-readiness-preflight prompt-optimizer "
                   "pr-evidence-reconcile verification-before-completion session-handoff-compact doc-coauthoring "
                   "speckit-specify speckit-plan speckit-tasks speckit-implement speckit-analyze icm-architect",
    "simplification": "ponytail ponytail-review ponytail-audit ponytail-debt ponytail-gain ponytail-help code-simplifier",
    "testing-security": "systematic-debugging property-based-testing mutation-testing differential-review post-patch-validation "
                        "canonical-evidence-audit spec-to-code-compliance runtime-authority-boundary-review security-review "
                        "supply-chain-risk-auditor secret-serialization gha-security-review semgrep codeql",
}
TRADING_ONLY = {"wp-predraft-inspector", "wp-minimum-test-plan", "wp-one-shot-review", "wp-readiness-preflight",
                "pr-evidence-reconcile", "session-handoff-compact", "canonical-evidence-audit", "runtime-authority-boundary-review"}
NOT_INSTALLED = [
    ("Microsoft SkillOpt", "https://github.com/microsoft/SkillOpt", "f1c96ee5e3ebbd375693e1b2b2ca7bce47c4a086",
     "Needs a frozen holdout of accepted JARVIS objectives; revisit after 12."),
    ("Microsoft TokenEconomizer", "https://github.com/microsoft/TokenEconomizer", "7cdeb264383e9600445b1d86a6d5a4304a540ead",
     "Learns from repeated sessions in one repository; revisit after 10 real worker sessions. The runner already limits "
     "tools and passes accepted lessons to the planner."),
    ("Addy Osmani agent-skills", "https://github.com/addyosmani/agent-skills", "abeb209c43eb9fff62ab078d48c16d8d11d6257c",
     "Overlaps installed testing and review skills; adopt one at a time on a measured gap."),
    ("Compound Engineering", "https://github.com/EveryInc/compound-engineering-plugin", "0352f7cf2ca479365503629f964d7b67432e6375",
     "Its reusable-lesson pattern is implemented as gateway knowledge records; the plugin would add a second workflow."),
    ("Superpowers", "https://github.com/obra/superpowers", "522986dabe61efd8bee711a6ffe30df679cf6195",
     "Supplied to Claude Code sessions by the host app, not installed or pinned by JARVIS."),
]


def digest(folder):
    h = hashlib.sha256()
    for f in sorted(p for p in folder.rglob("*") if p.is_file()):
        h.update(f.relative_to(folder).as_posix().encode() + b"\0" + hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def skill(name, group, folders, scope):
    here = {host: p for host, p in folders.items() if (p / "SKILL.md").is_file()}
    if not here:
        return {"name": name, "group": group, "status": "not-installed"}
    first = next(iter(here.values()))
    prov = json.loads((first / "PROVENANCE.json").read_text(encoding="utf-8")) if (first / "PROVENANCE.json").exists() else {}
    digests = {host: digest(p) for host, p in here.items()}
    return {
        "name": name, "group": group, "status": "installed", "scope": scope,
        "source": prov.get("source_repo", "unrecorded"), "revision": prov.get("pinned_commit", "unrecorded"),
        "license": prov.get("license", "unrecorded"), "digests": digests,
        "hosts_match": len(set(digests.values())) == 1, "supported_runtimes": sorted(here),
        "activation": "Loaded by the host only when its description matches the task",
        "verification": "files present and hashed; host execution is recorded separately in docs/VERIFICATION_LEDGER.md",
        "measured_benefit": None,
        "limitations": "Written for the trading repositories; its intent is covered by objective-delivery here"
                       if name in TRADING_ONLY else None,
        "rollback": "delete the project skill folder" if scope == "project" else "owner-managed; JARVIS never edits user-level skills",
    }


def main():
    rows = [skill(n, g, {h: d / n for h, d in HOSTS.items()}, "user") for g, names in WANTED.items() for n in names.split()]
    rows.insert(0, skill("objective-delivery", "engineering", {"claude-code": ROOT / ".claude/skills/objective-delivery",
                                                               "codex": ROOT / ".agents/skills/objective-delivery"}, "project"))
    rows[0].update(source="this repository", revision="versioned with the repository", license="project")
    tools = [{"name": c["id"], "group": "runtime-capability", "status": "active", "scope": f"project:{c['project']}",
              "source": c["source"], "revision": c["version"], "digests": {"wheel": c["sha256"]}, "license": c["license"],
              "supported_runtimes": ["jarvis-sandbox container"], "activation": "Admission check on every use",
              "verification": "tests/e2e/test_capability.py", "measured_benefit": "8/8 seeded defects vs 5/8 pyflakes and 1/8 syntax check",
              "rollback": f"python -m jarvis.capability disable {c['id']}"}
             for c in json.loads((ROOT / "config/capabilities.lock.json").read_text(encoding="utf-8"))]
    tools += [{"name": n, "group": "evaluated", "status": "deferred", "source": s, "revision": r, "license": "MIT", "limitations": why}
              for n, s, r, why in NOT_INSTALLED]
    out = {"generated": datetime.date.today().isoformat(), "generator": "scripts/skills_manifest.py", "capabilities": rows + tools}
    (ROOT / "config/engineering_capabilities.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    for status in ("installed", "active", "deferred", "not-installed"):
        print(status, [r["name"] for r in rows + tools if r["status"] == status])
    print("hosts differ:", [r["name"] for r in rows if r.get("hosts_match") is False])


if __name__ == "__main__":
    main()
