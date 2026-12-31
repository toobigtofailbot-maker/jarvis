# State
Updated 2026-12-31. Git and Hermes win over this file when they disagree.

## Now
- JARVIS-001 is merged. JARVIS-002 is in progress on `claude/project-thread-946qes`, pull request 2.
- The harness for it (skill registry and receipts, checker probes, evidence export) was reviewed and approved at `491ce1a`. All real objectives of JARVIS-002 run from exactly that commit.
- Objective `health-watchdog` (`t_8109083b`): planned as two dependent steps. The first is accepted at `49c6780`. The second waits for its third review at `b6e8a45`, which exists only on the workstation. Paused because the day's 14 worker jobs are used.
- Evidence so far is on branch `claude/jarvis-002-pilots`.
- Nothing is deployed. No server was bought.

## Next
1. Set the worker cap for the day, then run the same runner command again on the workstation. It continues at the open review.
2. Run the single-worker comparison, `diagnostics` (with one deliberate runner kill) and `knowledge` from `objectives/jarvis-002/`.
3. Merge the accepted work, run the hidden tests, review independently, finish the ledger and return the package.

## Waiting for the owner
| Need | Opens |
|---|---|
| Worker cap above 14 for the day | The remaining objectives |
| Paid GitHub plan, or a public repository | Branch protection; until then nothing technical stops a direct push to `main` |
| Dedicated server (not the trading server) | Per-project isolation of real workers, soak, recovery drill |
| `claude auth login` plus a separate OS user or container for it | Claude Code as a second worker, and a checker from another provider |

## Recovery points
| Point | Where |
|---|---|
| Foundation as received | `5de737b`, first commit on `main` |
| JARVIS-001 as merged | `7bbc5c7` |
| Harness used by the JARVIS-002 objectives | `491ce1a` |
| Runtime state | `.state/backups/`, made with `stack.py backup`; one was made before JARVIS-002 |
