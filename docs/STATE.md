# State
Updated 2027-01-01. Git and Hermes win over this file when they disagree.

## Now
- JARVIS-001 is merged. JARVIS-002 is merged (pull request 2, `7447c63`, the same tree as the reviewed head `1f29a32`).
- JARVIS-003 is built and waits for the authorised reviewer in pull request 8: private memory, ICM context, a steadier harness, and improvements that JARVIS gives itself. Results, limits and open points: [report](../evidence/jarvis-003/REPORT.md).
- Small tasks can go to free models (`903465b`): [FREE_MODELS](FREE_MODELS.md). JARVIS-003 did not use them.
- JARVIS-003 ran on a separate runtime. The workstation's own runtime still uses the version of JARVIS-002 and has no memory store yet.
- Objectives of JARVIS-002 ([report](../evidence/jarvis-002/REPORT.md)):

| Objective | Task | Result |
|---|---|---|
| Show why an objective is stuck | `t_6216d42c` | accepted at `0bc050f`: `jarvis/diagnostics.py`, `jarvis/diagnose.py` |
| Preview corrections to lessons | `t_d0063d8c` | accepted at `ae98782`: `jarvis/reconcile.py`, `jarvis/reconcile_preview.py` |
| Watch the runtime's health | `t_8109083b` | not accepted; last head `bb335bb`, only on the workstation |
| The same with one worker | `t_37e647e5` | not accepted; last head `92e07ec`, only on the workstation |

- Free-model delegation is merged (pull request 7, `903465b`, which replaced the closed pull request 4). What was shown and what was not: [FREE_MODELS](FREE_MODELS.md).
- The workstation's runtime was rebuilt from `7447c63` on 2027-01-01. Its backup was first restored into a throwaway stack. All 24 tables were the same there and in the live runtime afterwards. That rebuild is from before pull request 7, so the runtime's images do not include it.
- Nothing is deployed. No server was bought.

## Next
1. Independent reviewer: assess and squash merge the pull request of JARVIS-003.
2. Then rebuild the workstation's runtime from `main`: back up, `stack.py build`, `stack.py up`. Old lessons move into memory by themselves, and `.state/tokens/owner` appears.
3. Run `python -m jarvis.improve --rounds N` on confirmed improvements. Two in a row without repairing the harness is the first condition for a server ([ROADMAP](ROADMAP.md)).
4. Connect a first real second project, after the owner has named it ([OPERATIONS](OPERATIONS.md)).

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
| `main` with free-model delegation | `903465b` |
| Runtime images from before the rebuild | `jarvis-hermes:before-002`, `jarvis-sandbox:before-002` on the workstation |
| Harness used by the objectives | `491ce1a`, then `f09c222` |
| Runtime state | `.state/backups/`, made with `stack.py backup`; the last one is `after-jarvis-002-20270101.tgz` |
