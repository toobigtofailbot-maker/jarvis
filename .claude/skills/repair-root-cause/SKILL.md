---
name: repair-root-cause
description: Resolve review feedback on a JARVIS change by its cause. For the maker role when feedback exists.
---
1. **Reproduce first.** Turn each finding into a test that fails now. If it does not fail, find out why before you change anything.
2. **Trace to the source.** Follow the wrong value back to where it is first wrong. State the cause to yourself in one sentence; if you cannot, keep reading.
3. **Look for siblings.** Search for the same mistake in every caller and in the other branches of the same function.
4. **Fix once, at the source.** One change per cause. Do not add a guard further down that hides it, and do not loosen or delete a test.
5. **Prove it.** Run the new test, then the whole suite. Read the count of tests that ran, not only the exit code.
6. **Disagree with evidence.** If a finding is wrong, keep the code and add the test that shows the behaviour is right.
