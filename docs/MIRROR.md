# MIRROR: JARVIS-001
Expected against actual, and what changes because of it.

| Expected | Actual | Lesson, and where it now lives |
|---|---|---|
| Hermes might duplicate under load | It did, 10 rounds of 10 | The unguarded case stays in the test suite, so a fixed Hermes will be noticed |
| Worktrees are enough separation | A worker could redirect the owner's Git and run programs as the owner | Git metadata never comes from a worktree; attack tests cover it |
| One review would do | The second review still found two high-severity holes, one in a fix from the first | Changes to authority or isolation get reviewed again after fixing |
| Real workers could be tried early | Two early attempts failed: model unavailable, then usage limit | Such failures release the task and pause; they do not count against it |
| Local passes predict hosted passes | The first complete hosted run failed twice: fewer CPUs than the sandbox asked for, and a false alarm in the secret scan | Limits follow the host. Run the secret scan locally before pushing |
| Parallel tests are free | They exhausted Docker's networks and one test failed | Fewer stacks at once |
| The pilot would exercise decomposition | The planner sensibly made one task | The next objectives must need several |
| The checker would mostly agree | On the whole-objective pass it found a real crash that the first pass had missed | Keep the second look at the whole objective |

## Assumptions still untested
- That checkers from the same provider as the maker miss few shared mistakes.
- That results hold for larger objectives, several projects at once, or a full day.
- That Codex keeps protecting its own `.codex/` folder between attempts.

## Would do differently
Get hosted checks running on day one with a trivial change, and do the hostile review before building features on top of the worker boundary.
