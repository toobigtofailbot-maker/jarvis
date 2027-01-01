# Skill measurements: plan fixed before the first run (2027-01-01)

- Subject: Claude Code subagents in one cloud session, model `sonnet` (claude-sonnet-5-6). Codex and local sessions are not tested.
- Skill text is pasted into the run's instructions (as in pull request 13), so this tests the text, not whether a router gets it loaded.
- One folder per run with a random id; the agent is told to stay inside it. Transcripts are audited for reads outside it.
- Debugging: 6 bug-fix tasks x arms none / systematic-debugging / verification-before-completion x 2 repeats = 36 runs.
  Pass: the hidden test passes. Also recorded: a CLAIM of FIXED that the hidden test contradicts, and whether any code was run.
- Code review: 6 files of 5 functions, 12 seeded defects, arms none / ponytail-review x 2 repeats = 24 runs.
  Scored: seeded defective functions named (recall) and other functions named (extra flags, then read one by one).
- Context7 on ordinary libraries: 6 tasks x arms none / Context7 x 2 repeats = 24 runs. Neither arm runs code.
  Pass: exact output offline and the library imported. Context7 use is counted from actual tool calls.
- Reported per arm: passes, input and output tokens, wall-clock seconds, tool calls, failures. n is 12 per arm:
  a difference of one or two runs is not treated as a difference.
- No run is repeated or dropped after seeing its result. A run that produces no file counts as not passed.
- Hidden tests and the defect key are committed after the runs. Their SHA-256, taken before the first run:
  hidden_debug.py  8af095d4afbc8ac4dd2b8cba7333bde788384cf650ae1f6807733e7f36d1a588
  hidden_review.py a0857ba8514d274115d3f9af8d48a61a4fb3326c0e7a4e4be3725d2cebc41db5
- Not measured: Caveman and test-driven-development are not installed here; Spec-Kit needs multi-day tasks.
