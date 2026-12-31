# Decisions
| Decision | Why | Undo when |
|---|---|---|
| Hermes keeps the only task list; the gateway is the only code that touches it | Hermes alone duplicated a submission in 10 of 10 rounds under concurrency | Hermes makes its remote key unique itself |
| Unknown results are held and looked up, never retried | A retry after a crash can duplicate an effect | Never |
| Codex is both maker and checker, in separate sessions and with separate credentials | It is the only signed-in provider whose commands this host can isolate | Claude Code has its own OS user |
| A person merges | Tests share a process with the code they test, so a hostile change could fake a pass | The tests run outside the change's reach, and GitHub protects `main` |
| No cap for the day means no worker runs | Prevents runaway subscription use | |
| API-key logins are refused | No paid fallback without a preset budget | The owner sets a budget |
| ruff adopted, pyflakes rejected | 8 of 8 seeded defects against 5 of 8, no false alarms, 45 ms per file against 716 ms | A better candidate wins the same test |
| Standard library only | Fewer dependencies to trust | A capability passes adoption |
| One reviewed exception in the secret scan | The match was a public repository name; the exception names one line of one commit | |
