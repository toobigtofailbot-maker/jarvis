# Round two: plan, fixed 2027-01-01 before its first run

Owner's direction: adaptive selection, no firm conclusion from small trivial tasks, measure ICM, FreeLLMAPI, TokenEconomizer,
execution routing and complementary bundles on small, medium and complex objectives.

## Measured per run
Accepted (every hidden check passes), checks passed, total tokens (input and output where the host splits them), seconds,
tool calls, rework (further attempts needed until accepted), owner touches. Independent review of an output is a separate
measure and is `not run` unless a checker looked at it.

## What would count
A setup replaces the incumbent only if, over at least 6 runs each on at least 3 objectives, it is accepted at least 2 runs
more often, or equally often with 25% fewer total tokens. Anything less is a tie and the incumbent stays. Below that sample
size a result is a pilot and changes no rule. An objective every arm passes, or every arm fails the same way, cannot rank
arms: replace it.

## Objectives
| Size | Objective | Plain side | Status |
| --- | --- | --- | --- |
| Small | route.py does not count the Context7 connector | failed a hidden case 2/2 in round one | checks exist (`../hidden_bundle.py ctx7`) |
| Medium | admit post-patch-validation into the runtime skill registry (needs project conventions) | untouched copy fails 5 of 8 checks | this pilot |
| Complex | route.py reads measured results and changes what it requires | not tried | owned by the routing thread; write checks after its design |

## This pilot: ICM as a way of reading (3 runs, one per arm)
`none` (AGENTS.md and CLAUDE.md removed), `icm` (AGENTS.md first, open only what the objective touches), `full` (read all of
docs/ first). Claude Sonnet subagents. One run per arm: a direction at most.

check.py SHA-256: 887e10635213df7f5d4d166ffc3a5231579cb747e584f15123c4bbc52be1c1e7. It is committed after the runs.
