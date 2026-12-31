---
name: wp-readiness-preflight
description: "Run the repository's own deterministic WP readiness/spec checks on an existing WP draft in Polymarket or Crypto Perp Wedge and report their real output. Use only when asked to preflight or readiness-check a WP draft; never fabricates a certificate."
argument-hint: "[wp id / spec path]"
---

# wp-readiness-preflight

Call the real checks; do not re-implement them.
- **Polymarket**: `python -B tools/wp/wp_spec_guard.py --wp <id> --spec <path> [--certificate <path>] --format json` and `python -B tools/wp/wp_readiness_gate.py ...` (run `--help` first; flags differ by tool). `tools/git/preflight_sync_main.py` and `preflight_generated_artifact_guard.py` mutate or inspect git state: run them only when the user explicitly says a WP is starting.
- **CPW**: no WP readiness gate was verified at install time. Look under `tools/lab_readiness/`, `scripts/` and `docs/ai/codex/COMPACT_WP_TEMPLATE.md` / `WP_DRAFTING_STANDARD.md`. If no deterministic gate fits, say "no deterministic gate found" and do a manual checklist against those two docs, labelled manual.
Report: command, exit status, key result lines (e.g. `is_ready`, `status`, `error_codes`). If the tool needs a certificate you do not have, report `BLOCKED: certificate missing` - never create one. Use `python -B` so no `__pycache__` appears in the repo and re-check `git status --short` afterwards.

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
