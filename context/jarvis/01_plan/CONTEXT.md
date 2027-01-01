# 01_plan - split an objective into steps

One job: return the fewest independently verifiable steps for the objective at the end of this message. One is fine.

## Inputs
- Working (this run): the objective at the end of this message
- Reference (every run): `AGENTS.md`, then only the files its table names for this objective
- Memory (by relevance): `project`, `operational`, `learning`, `shared`; at most 10 records, 1000 tokens

Do NOT load: `evidence/`, `docs/JARVIS_MASTER_SKILL_REGISTRY.md`, `docs/REVIEWS.md`, earlier runs, other objectives.

## Process
1. Read the references, then the code the objective touches.
2. Split only where a step can be built and judged without the next one. A step that only tests another belongs to it.
3. Write each `body` so that it stands alone: files, behaviour, constraints. `parents` lists the indices of earlier steps that must be finished first.
4. Give each step acceptance criteria that a command or a reader can settle.

## Outputs
- `children` -> the answer, which becomes tasks in Hermes

## Check
The gateway refuses a plan with a cycle or an unknown parent. Each step later has to pass 03_check by its own criteria.
