# State
Updated 2027-01-01. Git and Hermes win over this file when they disagree.

## Now
- JARVIS-001 is merged. JARVIS-002 is merged (pull request 2, `7447c63`, the same tree as the reviewed head `1f29a32`).
- Three objectives ran with real workers at the reviewed harness `f09c222`, the first part of one at `491ce1a`. Two are accepted and their code is in `main`. One is not. Results, limits and open points: [report](../evidence/jarvis-002/REPORT.md).

| Objective | Task | Result |
|---|---|---|
| Show why an objective is stuck | `t_6216d42c` | accepted at `0bc050f`: `jarvis/diagnostics.py`, `jarvis/diagnose.py` |
| Preview corrections to lessons | `t_d0063d8c` | accepted at `ae98782`: `jarvis/reconcile.py`, `jarvis/reconcile_preview.py` |
| Watch the runtime's health | `t_8109083b` | not accepted; last head `bb335bb`, only on the workstation |
| The same with one worker | `t_37e647e5` | not accepted; last head `92e07ec`, only on the workstation |

- The workstation's runtime was rebuilt from `7447c63` on 2027-01-01. Its backup was first restored into a throwaway stack. All 24 tables were the same there and in the live runtime afterwards.
- Nothing is deployed. No server was bought.

## Next
1. Pull request 4 (free models through FreeLLMAPI) is rebuilt on `main` in its own work.
2. The owner authorised JARVIS-003 XL on 2027-01-01, including the proposals at the end of [MIRROR](MIRROR.md). It keeps its own records.

## To continue on the workstation
1. After a computer restart: `docker start jarvis-gateway-1 jarvis-worker-a-1 jarvis-worker-b-1 jarvis-verifier-a-1`.
2. A new objective: submit it, then run `python -m jarvis.runner` as in [OPERATIONS](OPERATIONS.md). No budget needs to be set: 15 jobs plus 12 per step.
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
| `main` with JARVIS-002 | `7447c63` |
| Runtime images from before the rebuild | `jarvis-hermes:before-002`, `jarvis-sandbox:before-002` on the workstation |
| Harness used by the objectives | `491ce1a`, then `f09c222` |
| Runtime state | `.state/backups/`, made with `stack.py backup`; the last one is `after-jarvis-002-20270101.tgz` |
