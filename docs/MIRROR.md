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

# MIRROR: JARVIS-002
| Expected | Actual | Lesson, and where it now lives |
|---|---|---|
| Repair rounds converge | Two of four runs were never accepted, and the other two needed three continuations. Every round found a new, rarer defect, in the end a delay of 2000.0000000000001 ms rounded down to a 2000 ms limit | A "must fix" should name a situation that can happen in the described use. Proposed for the next objective; not changed during the measured runs |
| A reviewer stops when the contract is met | 14 of the 35 rejections with a kept log (40 in all) were about ever rarer terminal escape sequences, in two objectives that each wrote their own filter | A shared, trusted text cleaner would remove the whole class. Proposed for the next objective |
| Continuing a blocked step keeps its work | It starts again from the last accepted work, so paid-for repairs were lost; an objective does keep them | Proposed: a step keeps its last head too, with a test |
| The isolation check is quick | It once took longer than its limit after a crash, and the runner stopped with an error | A timeout there now pauses the runner; tested against the old code |
| Hidden tests and the reviewer agree | The lead's hidden tests passed on the last heads of all four runs while the reviewer still found real, rare defects. In Run D one was serious: a correction from another project could block a valid local one | A hidden test pass is never reported as acceptance |
| The comparison of several steps with one worker gives an answer | Neither run was accepted, and the brief wants the first part accepted before the second is built, which one worker cannot show | Before a comparison, check the brief for criteria that one side cannot meet |
| The harness tests are reliable | Killing a process group is not immediate, so a test failed at random, and a worker then loosened that test | On Linux the runner waits until the processes are gone. On Windows a test of the heartbeat still failed once in four runs, because a file was not yet released. Running the original tests against the change exposed the loosening |
| A daily job cap paces the work | The subscription window filled first | The runner reads the real quota before every job and pauses at 95% |
| A clean local secret scan predicts the hosted one | The hosted scan reads every branch and failed on invented test values of another one | Scan all remote branches before pushing; exceptions are the same on every open branch |
| The runtime stays up | A person restarted the computer. Every task and record was there afterwards, but the runtime did not start by itself | Start it again by hand; a server or a restart policy fixes this later |

## Proposed for the next objective (all six are done in JARVIS-003)
1. One trusted function that cleans text for display, used by all modules. The two accepted filters stay as they are until then. Known in them: `diagnostics.py` is slow on one escape character followed by many line breaks (19 s for 50,000 characters; the runner cuts summaries at 3,900), and the preview keeps the character that reverses text direction (U+202E), which `diagnostics.py` removes.
2. A "must fix" names a situation from the described use. Anything rarer is recorded, not blocking. This changes the acceptance policy, so it needs its own review and a matched trial.
3. A blocked step keeps its last head, as an objective already does.
4. `jarvis/diagnose.py` calls an objective in `triage` "waiting", because the brief did not name that state. Run A looks healthier than it is there.
5. Restart policy for the runtime containers.
6. On Windows, wait until an ended job's processes have released their files.

# MIRROR: JARVIS-003
| Expected | Actual | Lesson, and where it now lives |
|---|---|---|
| Defining a "must fix" would end the hunt for rare faults | The definition made reviewers stricter | A rule for reviewers is tested on frozen commits before it ships (`experiments/review_rule.py`) |
| One run per case would show the effect | The first 8 reviews hid that the old wording misses a real fault half the time | At least four runs per case |
| Merged code of JARVIS-002 was settled | Each of 24 fresh reviews asked for changes to it, mostly for the same two real faults | They became the first improvements that JARVIS gave itself |
| My own review and passing tests were enough for the memory | A fresh reviewer found five faults that had to be fixed, among them a private record that reached workers through `improve`, and a test that had locked this in | Every route out of memory is now tested with a private record; an independent review stays mandatory |
| A test that does not finish has failed | On a busy computer it only means nobody knows | More time, and a commit that was sent back only for this may be checked again unchanged |
| Requiring two shared words keeps search precise | It lost records that one rare word identifies ("503") | Choices are made on one set of questions and reported on another |
| Deleting a row deletes the text | SQLite kept it in the file | The test looks for the text in every file of the state |
| Embeddings would be easy to compare | The workstation's application control refuses the library | It ran in a container; the gateway lives in one anyway |
| Windows keeps files locked after a job (proposal 6) | 0 of 60 trials reproduced it, with the old code as well | The wait was added on principle; the cause stays unproven |
