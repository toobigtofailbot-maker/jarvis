---
name: session-handoff-compact
description: "Write a small, accurate session handoff for Polymarket or Crypto Perp Wedge work: current state, evidence, blockers and exact resume steps. Use only when asked to hand off, compact or summarise a session for resumption."
---

# session-handoff-compact

Output at most ~35 lines, only facts you observed this session:
- **Repo/branch/HEAD** (short SHA) and `git status --short` result.
- **Done**: what changed or was verified, each with the evidence (command + result, file:line, PR/head SHA).
- **Not done / blocked**: exact blocker and who must decide.
- **Open risks / deferred items** (Polymarket: note whether `docs/deferred_items_log.md` needs an entry; do not edit it).
- **Resume**: the next 1-3 commands or reads, and files not to touch.
Mark anything unverified as "unverified". Do not restate repo policy or paste long logs.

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
