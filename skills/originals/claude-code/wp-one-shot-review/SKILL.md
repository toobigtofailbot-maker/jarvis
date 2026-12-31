---
name: wp-one-shot-review
description: "One-pass semantic review of a drafted WP or prompt for Polymarket or Crypto Perp Wedge: contradictions, frozen-scope violations, missing guards, unsafe authority. Use only when asked to review a WP draft before it is issued; single pass, no review loops."
argument-hint: "[draft path or pasted text]"
---

# wp-one-shot-review

One pass, one report. Check the draft against the repo's drafting standard (`docs/ai/codex/WP_DRAFTING_STANDARD.md`; Polymarket also `WP_SPEC_STANDARD.md`, CPW also `COMPACT_WP_TEMPLATE.md`):
- Internal contradictions (objective vs allowed files vs validation vs "do not" list).
- Scope: files outside the stated scope, frozen/protected paths (`PROTECTED_PATHS.md`), second concern smuggled in.
- Mandatory fields present (objective, allowed/forbidden files, validation, stop rules, report-back); do not drop mandatory fields to be concise.
- Authority: any step that grants live trading, credentials, order paths, capital or schema changes without explicit authorisation.
- Validation realism: commands exist in the repo and match the touched surface.
Output: BLOCKERS (must fix), WARNINGS, OK items. Do not rewrite the WP unless asked.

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
