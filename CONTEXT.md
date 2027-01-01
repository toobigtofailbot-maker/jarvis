# JARVIS - the pipeline

An objective is planned, built, checked, and learned from. Status is what Hermes and Git say; `python -m jarvis.report` prints it.

| Stage | Job | Output |
|---|---|---|
| submit | `POST /v1/events`, or `python -m jarvis.improve` | an objective in Hermes |
| [01_plan](context/jarvis/01_plan/CONTEXT.md) | split into steps | tasks in Hermes |
| [02_make](context/jarvis/02_make/CONTEXT.md) | build one step | a commit |
| [03_check](context/jarvis/03_check/CONTEXT.md) | judge that commit | a verdict, lessons, improvements |
| merge | a person or the authorised reviewer | `main` |

## The five layers

| Layer | Here | Loaded |
|---|---|---|
| L0 where am I | `AGENTS.md` | always |
| L1 where do I go | this file and each folder's `CONTEXT.md` | when routed |
| L2 what do I do | `context/<project>/<stage>/CONTEXT.md` | by the runner, one per job |
| L3 what rules apply | `docs/`, `.agents/skills/`, memory records | only what L2 allows or names |
| L4 what am I working on | the task in Hermes, the worktree, `.state/jobs/` | this run only |

Deviations from ICM: the numbered stages sit under `context/` because the code, not the workspace root, is the product. `AGENTS.md` ends with a few rules because it is the only file every tool loads by itself.
