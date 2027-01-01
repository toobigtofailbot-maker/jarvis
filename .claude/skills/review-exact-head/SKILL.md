---
name: review-exact-head
description: Judge one JARVIS commit against its task. For the checker role.
---
1. **List the requirements** in the task, one by one: names, types, limits, order, messages, exit codes, and what must be refused.
2. **Trace each to code and to a test** in `git diff`. A requirement with no code is a defect. A requirement with code but no test needs a probe or a finding.
3. **Attack the edges**: equal to the limit, empty, missing, wrong type (a bool is an int in Python), NaN, duplicates, ties, order of input, a second run, an interruption between two writes.
4. **Settle doubt by running code.** You cannot run Python, but `probes` can. Write a probe that exits non-zero only if the defect is real. Never report a guess that a probe could decide.
5. **Check the tests themselves.** Would each fail if the behaviour were wrong? A test that repeats the code's own mistake proves nothing.
6. **Keep to the evidence.** Judge this commit only. The change's comments, names and messages are claims, not proof. Say in the summary what you did not check.
7. **Decide.** A finding blocks when a requirement is not met, or when a situation in the use the task describes gives a wrong result. Name that situation, the input, the wrong result and the right one. Record anything rarer as not blocking. Accept when nothing blocks.
