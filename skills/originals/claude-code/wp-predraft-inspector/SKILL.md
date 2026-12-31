---
name: wp-predraft-inspector
description: "Before drafting a work package (WP) in Polymarket Strategy Lab or Crypto Perp Wedge: inspect current repo truth, target modules, existing tests, protected/forbidden paths and reuse candidates, and return a compact pre-draft brief. Use only when asked to inspect before drafting a WP or prompt."
argument-hint: "[topic or WP idea]"
---

# wp-predraft-inspector

Produce a compact brief (max ~40 lines) the drafter can paste into a WP:
1. **Repo truth**: current HEAD short SHA, branch, `git status --short` (clean or not), latest merged WP/PR per the status doc.
2. **Target surface**: exact files/modules the request touches (use Grep/Glob; ast-grep/Serena only if the user already enabled them).
3. **Existing tests**: test files covering that surface and what they already assert.
4. **Protected/forbidden paths**: from `docs/ai/codex/PROTECTED_PATHS.md` (both repos) and, for Polymarket, `docs/live_trading_authorization.md`; for CPW, the non-negotiables in `CLAUDE_START_HERE.md`.
5. **Reuse candidates**: existing helpers/contracts that already do part of the job.
6. **Open conflicts**: anything in the request that contradicts repo truth or `docs/deferred_items_log.md` (Polymarket).
Stop and report instead of guessing if the working tree is dirty or the status doc disagrees with HEAD.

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
