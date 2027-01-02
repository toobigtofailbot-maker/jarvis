# Decisions
| Decision | Why | Undo when |
|---|---|---|
| Hermes keeps the only task list; the gateway is the only code that touches it | Hermes alone duplicated a submission in 10 of 10 rounds under concurrency | Hermes makes its remote key unique itself |
| Unknown results are held and looked up, never retried | A retry after a crash can duplicate an effect | Never |
| Codex is both maker and checker, in separate sessions and with separate credentials | It is the only signed-in provider whose commands this host can isolate | Claude Code has its own OS user |
| A person merges | Tests share a process with the code they test, so a hostile change could fake a pass | The tests run outside the change's reach, and GitHub protects `main` |
| The job budget follows from the number of steps; the subscription's own usage report decides when to pause | A fixed 14 jobs a day stopped useful work at an arbitrary point, and the owner asked for this | Codex stops reporting usage |
| API-key logins are refused | No paid fallback without a preset budget | The owner sets a budget |
| ruff adopted, pyflakes rejected | 8 of 8 seeded defects against 5 of 8, no false alarms, 45 ms per file against 716 ms | A better candidate wins the same test |
| Standard library only | Fewer dependencies to trust | A capability passes adoption |
| One reviewed exception in the secret scan | The match was a public commit id; the exception names one line of one commit | |
| Workers are offered at most three skills by name and open them themselves | Loading everything costs context on every job, and only a printed file proves use | Skills are shown to help more when pasted in |
| Codex's own skill listing is off and `$name` mentions are broken up in prompts | Codex offers and pastes in every personal skill of the owner, past the registry | Codex gets a per-run allowlist |
| A skill receipt grants nothing; a missing one holds the result | Reading advice is not evidence that work is right, so acceptance still looks at the commit. The owner asked for routing to be required, so a worker that did not load its offered skills is asked once more and then fails | The extra job costs more than the skills help, on real jobs |
| Checkers ask for probes, the runner runs them | A checker has no Python of its own, and a doubt settled by running code beats one settled by reading | |
| The WP skills run as labelled equivalents | The originals are wrappers around scripts in the trading repositories, which stay isolated | Never |
| TokenEconomizer deferred | False alarms when failures differ only in numbers, and it would hide skills that sessions had not opened. On 102 real jobs its loop guard was silent, rightly, so it would have saved nothing | Real jobs that loop |
| SkillOpt may only propose edits | Its gate accepted an edit that widened authority. Given the scores of our review trial it agreed with the choice made by hand | Its gate checks authority as well |
| Memory is our own small store, not Hermes' | Hermes' built-in memory has no provenance, project scope or search, and loads everything into every session | Hermes offers scoped records with evidence |
| Records are found with SQLite's BM25, ten at most | On 58 fresh questions it found the right record in 66% of cases; the ten newest 17%, plain word overlap 66%, model2vec embeddings 74% with a quarter more text and a new dependency. The last three do not differ reliably at this size | A few hundred real records show a gap |
| Nothing merges by itself | Shared words cannot tell a contradiction from a repetition | A checker is measured to tell them apart |
| The review rule stays close to the old wording, with a `blocking` mark | A stricter definition of "must fix" was meant to calm reviews and did the opposite. In eight reviews of two commits with only rare faults, it blocked all eight, the old wording none, this one 1. Real faults rejected: 8, 6 and 8 of 8 | Another wording wins the same trial |
| Reviewed exceptions in the secret scan are the same on every open branch | The hosted scan reads all branches, so invented test values on one branch fail the check of another | The scan reads only the branch under test |
| CodeQL's one syntax warning stays | `tests/fixtures/lint/defects/syntax_error.py` is our own two-line negative example for the linter comparison (`config/needs/python-lint.json`, added in `c2489b0`). CodeQL had no open finding on `main` on 2026-12-31 | The linter comparison no longer needs it |
