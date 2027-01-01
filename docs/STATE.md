# State
Updated 2026-12-31. Git and Hermes win over this file when they disagree.

## Now
- JARVIS-001 is merged. JARVIS-002 is pull request 2, built on the workstation and waiting for the authorised reviewer, who squash merges it.
- Three objectives ran with real workers at the reviewed harness `f09c222`, the first part of one at `491ce1a`. Two are accepted and their code is in this branch. One is not. Results, limits and open points: [report](../evidence/jarvis-002/REPORT.md).

| Objective | Task | Result |
|---|---|---|
| Show why an objective is stuck | `t_6216d42c` | accepted at `0bc050f`: `jarvis/diagnostics.py`, `jarvis/diagnose.py` |
| Preview corrections to lessons | `t_d0063d8c` | accepted at `ae98782`: `jarvis/reconcile.py`, `jarvis/reconcile_preview.py` |
| Watch the runtime's health | `t_8109083b` | not accepted; last head `bb335bb`, only on the workstation |
| The same with one worker | `t_37e647e5` | not accepted; last head `92e07ec`, only on the workstation |

- Nothing is deployed. No server was bought.

## Next
1. Independent reviewer: assess and squash merge pull request 2, then pull request 4 after its rebuild.
2. JARVIS-003 is direction only ([ROADMAP](ROADMAP.md)). It should first take the proposals at the end of [MIRROR](MIRROR.md).

## To continue on the workstation
1. After a computer restart: `docker start jarvis-gateway-1 jarvis-worker-a-1 jarvis-worker-b-1 jarvis-verifier-a-1`.
2. A new objective: submit it, then run `python -m jarvis.runner` as in [OPERATIONS](OPERATIONS.md). The running gateway is the image from before this branch: until it is rebuilt, the operator sets a budget row whose period is the objective's id.
3. Only one runner per state folder. It refuses a second one.

## Waiting for the owner
| Need | Opens |
|---|---|
| Nothing today | |
| Later: a dedicated server, when the conditions in [ROADMAP](ROADMAP.md) hold | Separate OS users per project, soak, recovery drill, outside monitor |
| Later: `claude auth login` with a separate OS user or container | Claude Code as a second worker and a checker from another provider |

## Recovery points
| Point | Where |
|---|---|
| Foundation as received | `5de737b`, first commit on `main` |
| JARVIS-001 as merged | `7bbc5c7` |
| `main` before JARVIS-002 | `ab8e364` |
| Harness used by the objectives | `491ce1a`, then `f09c222` |
| Runtime state | `.state/backups/`, made with `stack.py backup` |
