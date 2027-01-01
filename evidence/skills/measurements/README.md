# What the routed skills changed, 2027-01-01

96 runs of Claude Code subagents (`claude-sonnet-5-6`) in one cloud session. [PLAN.md](PLAN.md) fixed the tasks, checks and
run counts before each comparison began (commits `249e99f` and `dc9aa78`).

**These are early, provisional results. Do not decide from them that a skill is useless or should be dropped.** The tasks
were mostly too easy to separate the arms and the samples are small. In these runs no skill, alone or together, made a
difference the checks can tell from chance, and each added time or tokens. [Round two](round2/README.md) continues the work.

## One skill at a time (84 runs, 12 per arm)

| Work | Arm | Passed | Total tokens | Summed seconds | Tool calls |
| --- | --- | --- | --- | --- | --- |
| Bug fixes | none | 7/12 | 589,455 | 128 | 42 |
| | systematic-debugging | 6/12 | 645,692 (+10%) | 159 | 54 |
| | verification-before-completion | 6/12 | 617,291 (+5%) | 154 | 52 |
| Code review | none | 12/12, recall 24/24 | 582,606 | 82 | 36 |
| | ponytail-review | 12/12, recall 24/24 | 606,151 (+4%) | 87 | 38 |
| Stable libraries | none | 11/12 | 576,353 | 68 | 24 |
| | Context7 | 12/12 | 613,568 (+6%) | 134 (2.0x) | 58 |

- **Bug fixes.** All 36 runs fixed the bug that was reported (read from the per-assertion output, `diag.py`; this split was
  made after seeing the results). All 17 failures are a second defect beside it that the hidden test also checks and the
  report did not mention: `=` inside a value, a rename colliding with its own slug, a one-level config merge. No arm found
  these more often. All 36 claimed `FIXED`, which was true of the reported bug.
- **Code review.** Every run found all 12 seeded defects. The one "extra" flag, in 4 runs across both arms, is a real
  defect I had not seeded (`can_edit` allows a user with no id to edit a document with no owner). The test is at its
  ceiling and cannot rank the arms.
- **Context7 on click, Jinja2, requests, dateutil, SQLite FTS5 and PyYAML.** The one miss without it printed the right
  values on one line instead of two. With it, runs made about three more tool calls each and took twice as long. Pull
  request 13 measured the opposite case, recently changed libraries: 13/16 with it, 6/16 without (Codex).

## The routed skills together against a plain session (12 runs, 6 per arm)

Three JARVIS tasks on a copy of `main`. "bundle" had `AGENTS.md`, the skill files `route.py` named and, where it named it,
Context7. "plain" had them removed.

| | plain | bundle |
| --- | --- | --- |
| Passed every hidden check | 3/6 | 4/6 |
| Did what the task asked (hidden cases beyond it left out) | 5/6 | 6/6 |
| Total tokens | 369,702 | 464,802 (+26%) |
| Summed seconds | 162 | 504 (3.1x) |
| Tool calls, mean | 4 | 8 |
| Owner touches | 0 | 0 |

- One run in six is not a difference.
- All four runs of the Context7 task fixed the reported connector name and none handled the capitalised plugin form
  `mcp__plugin_Context7_Context7__query-docs`.
- **A fault in my harness, corrected after the runs.** The copies had no `.git` or `evidence/`, so some existing tests fail
  untouched. The first scoring read that as 0/12. The check now counts only tests that fail in a run and not in an untouched
  copy (`score_b.py`, `hidden_bundle.py`). The hidden cases did not change; the committed file differs from the hashed one
  only in that function.

## Provisional recommendation

The owner has since approved adaptive Context7 routing (pull request 17).

| Skill | Recommendation | Why |
| --- | --- | --- |
| Context7 | Require for upgrades, migrations, a named or recently changed version, or a failure that looks like a changed API. Otherwise use when relevant. | Large gain on changed APIs (PR 13), none on stable ones at twice the time. |
| systematic-debugging | Keep the current rule, marked unproven. Test on harder bugs before relying on it. | No gain, +10% tokens. A tie keeps the incumbent. |
| verification-before-completion | Same. | No gain, +5% tokens. Every run already ran its code. |
| ponytail-review | Same. Independent review is a separate gate and is unaffected. | Test at ceiling. |

**A routing fault found on the way:** `CONTEXT7` in `scripts/route.py` is case-sensitive, so the claude.ai connector
(`mcp__Context7__query-docs`) is never counted and a session that used it is sent back. Making the pattern ignore case
fixes both capitalised forms. The change is handed to the thread that is editing `route.py`.

## What this does not show

- Claude subagents in the cloud only. Codex and local sessions may differ.
- The skill text was pasted or listed for reading. Whether the router gets it loaded is not tested.
- Every subagent also loads this session's `CLAUDE.md`, in all arms.
- Total tokens are what the harness reports per subagent: about 48,000 of each is fixed overhead, and input and output are
  not split. Subagent transcripts were not available, so tool calls are counts only and "stayed inside its folder" was
  instructed but not audited. One run reported writing two temporary files outside its folder and deleting them. The hidden
  tests were encrypted and absent from disk during the runs.
- Context7 lookups are inferred from the tool-call counts, not read from a log.
- Not measured: FreeLLMAPI (its router is on the owner's machine), TokenEconomizer (not installed), ICM by itself,
  execution routing, Caveman and test-driven development (not installed), Spec-Kit (needs larger tasks).

## Files

`tasks_*.py`, `setup*.py` make the runs; `score*.py` score them; `results.json` and `bundle_results.json` hold one row per
run; `answers/` and `bundle_diffs/` hold what the runs wrote.
