---
name: canonical-evidence-audit
description: "Audit research/evidence artifacts in Polymarket or Crypto Perp Wedge for provenance, denominators, timestamps, idempotency and authority before they are cited as canonical. Use only when asked to audit evidence, a result table or a canonical artifact."
argument-hint: "[artifact path]"
---

# canonical-evidence-audit

For each artifact or number being relied on, answer with `file:line` evidence:
1. **Provenance**: producing script/commit, input data identity (hash, source, version).
2. **Denominator**: what population counts are divided by; excluded rows and why.
3. **Time**: timestamp field and timezone, as-of vs event time, look-ahead or survivorship exposure.
4. **Idempotency**: rerun yields identical output; no hidden randomness or wall-clock dependence.
5. **Authority**: is the artifact canonical or advisory/shadow? Research artifacts have no execution authority (both repos' rules).
6. **Consistency**: totals reconcile across tables and with the status doc.
Output PASS / FAIL / UNVERIFIED per item. Never regenerate artifacts or touch `data/` / `local_data/`.

## Repo detection (do first, read-only)
Run `git rev-parse --show-toplevel` and `git remote get-url origin`, then pick the rulebook:
- **Polymarket** (`polymarket-strategy-lab`): root has `AI_CODING_AGENT_START_HERE.md`. Authority order: `AGENTS.md` -> `AI_CODING_AGENT_START_HERE.md` -> `CLAUDE_START_HERE.md` -> `docs/project_status.md` -> `docs/repo_truth_index.md` -> `docs/deferred_items_log.md` -> `docs/ai/codex/README.md` -> `docs/ai/codex/WP_EXECUTION_STATE_MACHINE.md`.
- **CPW** (`crypto-perp-wedge`): root has `docs/project_status.md` and a BTCUSDT `CLAUDE_START_HERE.md`. Authority order: `docs/project_status.md` -> `CLAUDE_START_HERE.md` -> `AGENTS.md` -> `docs/runbook.md` -> `docs/decisions.md`; nested `src/AGENTS.override.md` constrains local work only.
- Neither: stop and ask which repo applies. Never mix the two rulebooks. Verify a file exists before citing it; report a missing one instead of inventing it.

## Hard rules
- Read-only: no edits, commits, pushes, PRs, branch changes, dependency installs or CI runs in the target repo. Write nothing outside the reply unless the user names a file.
- The active WP and repo truth outrank this skill; it adds no scope, validation, or authority of its own. Do not create shadow WPs, invented validators, or SHA/test-count claims you did not observe.
- Never read secret files' values (`.env`, `secrets/`, keys). Report only that they exist.
- Cite every claim as `file:line`, a command you ran with its output, or "not verified".
