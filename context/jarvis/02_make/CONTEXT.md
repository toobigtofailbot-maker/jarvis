# 02_make - build one step

One job: complete the task at the end of this message in the current worktree with the smallest correct change, including tests.

## Inputs
- Working (this run): the task, what accepted steps before it did, and any feedback to resolve, all in this message
- Reference (every run): `AGENTS.md`, then only the files its table names for this task
- Memory (by relevance): `project`, `operational`, `learning`, `shared`; at most 10 records, 1000 tokens

Do NOT load: `evidence/`, `docs/JARVIS_MASTER_SKILL_REGISTRY.md`, `docs/REVIEWS.md`, earlier runs, other objectives.

## Process
1. Read the references and the code the task touches, with its callers and tests.
2. Resolve feedback at its cause, and look for the same fault elsewhere in your change.
3. Change only what the task needs. Add a test that fails without the change.
4. Run the tests with the command given below. Do not commit; the runner does.

## Outputs
- the changed files -> this worktree

## Check
The runner exports the exact commit and runs all tests and the linter without network. Then 03_check judges it.
