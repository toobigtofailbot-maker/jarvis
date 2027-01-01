"""Record which engineering skills are really on this machine: python scripts/skills_manifest.py

Writes config/engineering_capabilities.json from files on disk, never from an inventory.
"""
import datetime, hashlib, json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from scripts.route import bundled

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOSTS = {"claude-code": pathlib.Path.home() / ".claude/skills", "codex": pathlib.Path.home() / ".codex/skills",
         "agents": pathlib.Path.home() / ".agents/skills"}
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
# The installed folders carry no provenance file. Their digests equal these public commits exactly.
PONYTAIL = {"ponytail": "84740e3d344b69b4a133201fa519eb37a62a2b2a", "ponytail-review": "79c099b752c86096126b7a7105cf756458d4c535",
            "ponytail-audit": "c01848810e995f356b91dfcf5d1d24fa8c5dda67", "ponytail-debt": "30d6b898ae74d4361da346a2bdefd71c67692e3f",
            "ponytail-gain": "4b7c7b9028a008c987dbd88ac8241b35e482cadc", "ponytail-help": "84740e3d344b69b4a133201fa519eb37a62a2b2a"}
# A copy gets that provenance only while it is byte for byte the one that was compared.
PONYTAIL_DIGESTS = {
    "ponytail": {"bb17da9b04f6ebedf3176739d5d54d7f3d085d6d4f547a857e02161574613b33"},
    "ponytail-audit": {"d42624701c82bb128c4718f3117fa07bedad906883eda8a864b1b5d1141aa672"},
    "ponytail-debt": {"5bd73308df6909a4458a880c5db663be9aedea83e9f559781830dedfd82a5769"},
    "ponytail-gain": {"7d62d315ed1f6c50280c5002c5c45603ca7cf4e3cf7e7f23b26ec464b77fa0a2"},
    "ponytail-help": {"625790f1f8b8a01f81b6039d374dc3517c2a9db79a1dbdc6b4a9b9f3a7f86fd7"},
    "ponytail-review": {"a475a06c5427ec1cb40a9dc1e54a894ce15f4238ba48799ae872f3bbd5d91239"},
}
NOT_INSTALLED = [
    ("Microsoft SkillOpt", "https://github.com/microsoft/SkillOpt", "db2f42741334c0c045e46323be31c9e877d72722",
     "Its gate works offline on our fixture but also accepts an edit that widens authority, so it may only propose. Needs a holdout of accepted objectives."),
    ("Microsoft TokenEconomizer", "https://github.com/microsoft/TokenEconomizer", "7cdeb264383e9600445b1d86a6d5a4304a540ead",
     "On our fixture it would switch off skills in repositories whose sessions do not read them, and its loop guard cannot "
     "tell failures apart that differ only in numbers. Workers also ignore user plugins by design."),
    ("Addy Osmani agent-skills", "https://github.com/addyosmani/agent-skills", "abeb209c43eb9fff62ab078d48c16d8d11d6257c",
     "Overlaps installed testing and review skills; adopt one at a time on a measured gap."),
    ("Compound Engineering", "https://github.com/EveryInc/compound-engineering-plugin", "0352f7cf2ca479365503629f964d7b67432e6375",
     "Its reusable-lesson pattern is implemented as gateway knowledge records; the plugin would add a second workflow."),
    ("Superpowers", "https://github.com/obra/superpowers", "522986dabe61efd8bee711a6ffe30df679cf6195",
     "The whole pack is not installed or pinned. Its systematic-debugging and verification-before-completion skills are, "
     "as standalone copies with the pack's hooks left out."),
    ("Composio", "https://github.com/ComposioHQ/composio", "not pinned",
     "Hosted connector gateway. Not installed on any host. Needs an account and gives a third party OAuth access to other "
     "apps, so it waits for a named app JARVIS must reach and the owner's consent."),
    ("Apify Store", "https://github.com/apify/apify-mcp-server", "not pinned",
     "Hosted web-data actors, paid by use. Not installed. No objective needs scraping yet."),
]
# Hosts that are not skill folders. Facts checked by hand on the date in docs/SKILL_ASSESSMENT.md.
HOST_TOOLS = [
    ("insecure-defaults-audit", "runtime", "installed", "a skill in the owner's native Hermes install"),
    ("context7 MCP server", "mcp", "configured", "project .mcp.json for Claude Code (waits for a one-time approval); user config for Codex"),
    ("microsoft-docs plugin 0.3.1", "plugin", "installed", "Claude Code user scope, connected"),
    ("frontend-design plugin 1.1.1", "plugin", "installed", "Claude Code user scope"),
    ("apple-design plugin 1.0.0", "plugin", "installed", "Claude Code user scope"),
    ("Codex bundled plugins", "plugin", "installed", "documents, pdf, spreadsheets, presentations, browser, chrome, computer use; "
     "computer use stays reachable in a read-only sandbox, so pass --ignore-user-config to unattended runs"),
    ("Hermes bundled skills", "runtime", "installed", "in the gateway image under /opt/hermes/skills and optional-skills; "
     "JARVIS workers do not use them, they get config/skills.json only"),
    ("Codex CLI 0.142.0 (global)", "tool", "outdated", "refuses the configured model; the pinned tools/workers 0.180.0 runs it"),
]


def digest(folder):
    h = hashlib.sha256()
    for f in sorted(p for p in folder.rglob("*") if p.is_file()):
        h.update(f.relative_to(folder).as_posix().encode() + b"\0" + hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


# A plugin's provenance file names the marketplace that listed it; these commits belong to the repository that wrote them.
AUTHORS = {"caa3d670bf2814171dba4f7346ece5080964021e": "https://github.com/MicrosoftDocs/mcp"}


def skill(name, group, folders, scope):
    here = {host: p for host, p in folders.items() if (p / "SKILL.md").is_file()}
    if not here:
        return {"name": name, "group": group, "status": "not-installed"}
    first = next(iter(here.values()))
    prov = json.loads((first / "PROVENANCE.json").read_text(encoding="utf-8")) if (first / "PROVENANCE.json").exists() else {}
    if name in PONYTAIL and not prov and {digest(p) for p in here.values()} <= PONYTAIL_DIGESTS.get(name, set()):
        prov = {"source_repo": "https://github.com/DietrichGebert/ponytail", "pinned_commit": PONYTAIL[name], "license": "MIT"}
    digests = {host: digest(p) for host, p in here.items()}
    return {
        "name": name, "group": group, "status": "installed", "scope": scope,
        "source": AUTHORS.get(prov.get("pinned_commit"), prov.get("source_repo", "unrecorded")), "revision": prov.get("pinned_commit", "unrecorded"),
        "license": prov.get("license", "unrecorded"), "digests": digests,
        "hosts_match": len(set(digests.values())) == 1, "supported_runtimes": sorted(here),
        "activation": "Loaded by the host only when its description matches the task",
        "verification": "files present and hashed; host execution is recorded separately in docs/VERIFICATION_LEDGER.md",
        "measured_benefit": None,
        "limitations": "Written for the trading repositories; its checks are carried by the stage skills in config/skills.json"
                       if name in TRADING_ONLY else None,
        "rollback": "delete the project skill folder" if scope == "project" else "owner-managed; JARVIS never edits user-level skills",
    }


def assessment():
    lines = (ROOT / "config/skill_assessment.tsv").read_text(encoding="utf-8").splitlines()
    keys = ("family", "applies_to", "disposition", "essence", "use_when", "skip_when")
    return {f[0]: dict(zip(keys, f[1:], strict=True)) for f in (x.split("\t") for x in lines if x and not x.startswith("#"))}


def records(rows):
    """The human view of the same rows, one record per capability."""
    seen = json.loads((ROOT / "evidence/skills/usage.json").read_text(encoding="utf-8"))["seen"]
    out = ["# Capability records", "", "Generated by `python scripts/skills_manifest.py`; do not edit. Judgements come from "
           "`config/skill_assessment.tsv`. Use counts come from `evidence/skills/usage.json` (this project's local logs "
           "only) and mean a skill was opened, not that it helped. Measured benefit is unknown unless a row says otherwise. "
           "`unrecorded` means unknown.", ""]
    for c in sorted(rows, key=lambda r: (r.get("family", ""), r["name"])):
        used = ", ".join(f"{u['host']} {u['name']} {u['times']}x, last {u['last']}" for u in seen
                         if u["kind"] == "skill" and u["name"] == c["name"]
                         or c["name"].startswith("context7") and c["name"] != "context7-mcp"
                         and u["kind"] == "mcp" and u["name"].startswith("context7__")) or "none observed"
        digests = ", ".join(f"{h} {d[:12]}" for h, d in c.get("digests", {}).items()) or "none"
        out += [f"## {c['name']}", "",
                f"- {c.get('essence', 'not assessed')}. Family: {c.get('family', '-')}. **{c.get('disposition', 'not assessed')}**; "
                f"applies to {c.get('applies_to', '-')}.",
                f"- Use: {c.get('use_when', '-')}. Skip: {c.get('skip_when', '-')}.",
                f"- Status: {c['status']} ({', '.join(c.get('supported_runtimes', [])) or c.get('group')}). Opened: {used}.",
                f"- Source: {c.get('source', '-')}; revision {c.get('revision', '-')}; license {c.get('license', '-')}; digest {digests}."]
        if c.get("measured_benefit"):
            out.append(f"- Measured: {c['measured_benefit']}.")
        if c.get("limitations"):
            out.append(f"- Note: {c['limitations']}")
        out += [f"- Rollback: {c.get('rollback', 'remove the host entry')}.", ""]
    return "\n".join(out)


def main():
    wanted = {n: g for g, names in WANTED.items() for n in names.split()}
    own = {p.parent.name for d in (".claude/skills", ".agents/skills") for p in (ROOT / d).glob("*/SKILL.md")}
    known = assessment()      # this file is public: an installed skill is published only after someone assessed it
    new = []
    for d in HOSTS.values():
        for p in d.glob("*/SKILL.md"):
            if p.parent.name in known:
                wanted.setdefault(p.parent.name, "other")
            else:
                new.append(p.parent.name)
    print("installed, not assessed, not published:", sorted(set(new) - set(wanted) - own) or "none")
    rows = [skill(n, g, {h: d / n for h, d in HOSTS.items()}, "user") for n, g in wanted.items() if n not in own]
    unassessed = sorted(own - set(known))
    own &= set(known)
    if unassessed:
        print("project skills not assessed, not published:", unassessed)
    for n, (plugin, host, folder) in sorted(bundled().items()):
        if n in known and n not in wanted and n not in own:
            rows.append({"name": n, "group": "bundled", "status": "installed", "scope": "user", "source": f"{host} bundle {plugin}",
                         "revision": "ships with the host", "license": "unrecorded", "digests": {host: digest(folder)},
                         "supported_runtimes": [host], "rollback": "turn the plugin off in the host; owner-managed"})
    for n in sorted(own, reverse=True):
        row = skill(n, "engineering", {"claude-code": ROOT / ".claude/skills" / n, "codex": ROOT / ".agents/skills" / n}, "project")
        if not n.startswith("ponytail"):
            row.update(source="this repository", revision="versioned with the repository", license="project")
        rows.insert(0, row)
    tools = [{"name": c["id"], "group": "runtime-capability", "status": "active", "scope": f"project:{c['project']}",
              "source": c["source"], "revision": c["version"], "digests": {"wheel": c["sha256"]}, "license": c["license"],
              "supported_runtimes": ["jarvis-sandbox container"], "activation": "Admission check on every use",
              "verification": "tests/e2e/test_capability.py", "measured_benefit": "8/8 seeded defects vs 5/8 pyflakes and 1/8 syntax check",
              "rollback": f"python -m jarvis.capability disable {c['id']}"}
             for c in json.loads((ROOT / "config/capabilities.lock.json").read_text(encoding="utf-8"))]
    tools += [{"name": n, "group": "evaluated", "status": "deferred", "source": s, "revision": r,
               "license": "unrecorded" if r == "not pinned" else "MIT", "limitations": why}
              for n, s, r, why in NOT_INSTALLED]
    tools += [{"name": n, "group": g, "status": st, "limitations": note} for n, g, st, note in HOST_TOOLS]
    for row in rows + tools:
        row.update(known.get(row["name"], {}))
    rows += [{"name": "context7", "group": "routing", "status": "configured", **known["context7"]}]
    # Measured results are written into the registry by hand or by a benchmark, so a rebuild keeps them.
    old = json.loads((ROOT / "config/engineering_capabilities.json").read_text(encoding="utf-8"))["capabilities"]
    kept = {c["name"]: c["results"] for c in old if "results" in c}
    for row in rows + tools:
        if row["name"] in kept:
            row["results"] = kept[row["name"]]
    print("not assessed:", [r["name"] for r in rows + tools if "disposition" not in r])
    out = {"generated": datetime.date.today().isoformat(), "generator": "scripts/skills_manifest.py", "capabilities": rows + tools}
    (ROOT / "docs/SKILL_RECORDS.md").write_text(records(rows + tools), encoding="utf-8", newline="\n")
    (ROOT / "config/engineering_capabilities.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    for status in ("installed", "active", "deferred", "not-installed"):
        print(status, [r["name"] for r in rows + tools if r["status"] == status])
    print("hosts differ:", [r["name"] for r in rows if r.get("hosts_match") is False])


if __name__ == "__main__":
    main()
