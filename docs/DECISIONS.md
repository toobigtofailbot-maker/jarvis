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
| TokenEconomizer deferred | False alarms when failures differ only in numbers, and it would hide skills that sessions had not opened | A release that fixes both, measured on real jobs |
| SkillOpt may only propose edits | Its gate accepted an edit that widened authority | Its gate checks authority as well |
| Reviewed exceptions in the secret scan are the same on every open branch | The hosted scan reads all branches, so invented test values on one branch fail the check of another | The scan reads only the branch under test |
| CodeQL's one syntax warning stays | `tests/fixtures/lint/defects/syntax_error.py` is our own two-line negative example for the linter comparison (`config/needs/python-lint.json`, added in `c2489b0`). CodeQL had no open finding on `main` on 2026-12-31 | The linter comparison no longer needs it |
