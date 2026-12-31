---
name: runtime-authority-boundary-review
description: "Check that a change in Polymarket or Crypto Perp Wedge keeps research/paper separated from live trading, credentials, order paths and capital authority. Use only when a change touches runtime, execution, OMS, risk, safe-mode, secrets or promotion of a research artifact."
argument-hint: "[diff or file]"
---

# runtime-authority-boundary-review

Verify, with `file:line` evidence, that the change does NOT:
- add or enable a live order path, venue client, or live-mode flag (Polymarket: only if `docs/live_trading_authorization.md` authorises; CPW: no agentic execution or autonomous risk/execution changes);
- read, write, log or default credentials/keys (`secrets/`, env fallbacks);
- let a strategy, agent, Hermes or AI output bypass the deterministic risk engine / execution gateway;
- promote a research, advisory or shadow artifact to execution authority without an approved WP;
- touch protected boundaries (OMS, reconciliation, risk caps, overlay, safe mode, kill-switch) outside explicit authorisation.
Output: BOUNDARY_INTACT / BOUNDARY_AT_RISK / BOUNDARY_VIOLATED with the controlling doc for each. Stop and escalate on any violation.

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
