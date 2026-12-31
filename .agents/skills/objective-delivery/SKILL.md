---
name: objective-delivery
description: Deliver a JARVIS objective end to end - plan, implement, verify, review, hand off. Use for any change to this repository beyond a trivial edit, or when resuming work.
---
1. **Resume.** Read `docs/STATE.md`, then only the files the objective touches. Trust Git and Hermes over any narrative.
2. **Frame.** Write the acceptance checks first, including one negative test per new boundary. If a requirement is ambiguous, pick the narrower reading and record it.
3. **Reuse.** Check `config/capabilities.lock.json` before adding a tool. A gap goes through `python -m jarvis.capability adopt <need>`, not an ad-hoc install.
4. **Build.** Use one maker by default; use parallel worktrees only for disjoint files. Make the smallest correct change.
5. **Verify.** `python scripts/verify.py` runs every suite in parallel and writes `runs/verification.json` bound to the head. Say which parts were real, scripted or not run.
6. **Review.** Changes to authority, isolation, workers or CI need a fresh-context checker on the exact head. Give it the objective and commit, not your reasoning. A new head needs a new verdict.
7. **Close.** Update `docs/STATE.md` and any changed row of `docs/VERIFICATION_LEDGER.md`. If the same defect appears twice, change the process or add a test, not a reminder.
