---
name: pr-evidence-reconcile
description: "Reconcile what a pull request actually shows (posted body, head commit SHA, CI results, approvals) against what an agent report claims, in Polymarket or Crypto Perp Wedge. Use only when asked to verify PR evidence or a 'ready for review' claim."
argument-hint: "[PR number]"
---

# pr-evidence-reconcile

Use posted state, not summaries (read-only `gh`):
- `gh pr view <n> --repo <owner/repo> --json headRefOid,state,isDraft,mergeable,reviewDecision,statusCheckRollup,files,body`
- `git rev-parse` of the claimed head vs `headRefOid`; flag any mismatch.
- Polymarket: `python -B tools/git/posted_pr_evidence_verifier.py --repo <owner/repo> --pr <n> --expected-head <sha> --format json` and, for a local body file, `tools/git/pr_evidence_consistency_guard.py`; policy in `docs/ai/codex/PR_EVIDENCE_REPORTING_DISCIPLINE.md` and `POSTED_GITHUB_EVIDENCE_VERIFICATION.md`.
- CPW: `docs/ai/codex/PR_REVIEW_CHECKLIST.md` and `WP_EXECUTION_REPORT.md`.
Compare: claimed head vs actual, claimed test counts/commands vs CI checks, files changed vs allowed scope, network-usage wording, approvals. Output a claim | evidence | match? table. Never post comments or approve.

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
