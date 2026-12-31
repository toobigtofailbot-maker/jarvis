---
name: wp-minimum-test-plan
description: "Map a proposed change in Polymarket or Crypto Perp Wedge to the minimum justified test plan: existing tests to run, missing negative tests, and the repo's mandatory validations. Use only when asked for a test plan for a WP or change."
argument-hint: "[change description]"
---

# wp-minimum-test-plan

1. Read the validation matrix: `docs/ai/codex/VALIDATION_MATRIX.md` (both repos; CPW also `VALIDATION_POLICY.md`; Polymarket also `NEGATIVE_TEST_MATRIX_POLICY.md`). Identify the package class and its mandatory validations - these are not optional and are never trimmed for speed.
2. List existing tests touching the changed files (Grep test imports/names). Give exact `pytest` node ids or paths, not wildcards.
3. List missing negative/edge tests the policy requires (invalid input, restart/replay, empty, boundary, precision).
4. Add property-based or mutation testing only where the change defines a real invariant, and say it is optional.
Output a table: test | exists? | purpose | mandatory?. Do not run the suite unless asked.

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
