# State
Updated 2026-12-30. Git and Hermes win over this file when they disagree.

## Now
- Objective JARVIS-001 is built on branch `objective/jarvis-001`, draft pull request 1. The owner merges it.
- The runtime works on this workstation with real Codex workers on a ChatGPT subscription.
- First self-build is done: Hermes objective `t_143eb12e`, the owner status report (`python -m jarvis.report`), accepted at `fcab060` after one repair.
- Nothing is deployed. No server was bought.

## Next
1. Owner merges pull request 1.
2. JARVIS-002, first part: run three larger objectives, each needing at least two dependent tasks, and record repairs, tokens and owner interventions per accepted objective. This tests decomposition, which the pilot did not.
3. JARVIS-002, second part, once a dedicated server exists: one OS user and one login per project, encrypted backup restored elsewhere, a watchdog that notifies, then a 24-hour run.

## Waiting for the owner
| Need | Opens |
|---|---|
| Merge pull request 1 | Everything after it |
| Paid GitHub plan, or a public repository | Branch protection; until then nothing technical stops a direct push to `main` |
| Dedicated server (not the trading server) | Per-project isolation of real workers, soak, recovery drill |
| `claude auth login` plus a separate OS user or container for it | Claude Code as a second worker, and a checker from another provider |

## Recovery points
| Point | Where |
|---|---|
| Foundation as received | `5de737b`, first commit on `main` |
| Last approved runtime before the pilot | `39fef66` |
| Runtime state | `.state/backups/`, made with `stack.py backup` |
