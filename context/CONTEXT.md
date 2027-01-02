# context - what each worker is told

One folder per project, one per stage inside it. The runner reads the stage's `CONTEXT.md` from the trusted checkout, never from the worktree under change, and puts it in front of the job.

| Stage | Who | Job |
|---|---|---|
| `01_plan` | planner | split an objective into steps |
| `02_make` | maker | build one step |
| `03_check` | checker | judge one exact commit |

- The line that starts with `- Memory` is the permission: which shelves, how many records, how many tokens. `python -m jarvis.context` prints them all and fails on a contract that is missing or asks for too much. Without a contract a project's work does not start.
- A new project: copy `_templates/project` to its name, add it with a new `key` to `config/projects.json`, then run `python scripts/stack.py up`. It gets its own board, tokens and shelves. Its workers see nothing of another project, except records the owner shares with it.
- `_templates/memory` is the blank workspace that `python -m jarvis.recall export` fills.

Deviation from ICM: there is no `output/` folder here. A stage's output is a task in Hermes and a commit in Git, because those survive crashes and Hermes is the only task owner.
