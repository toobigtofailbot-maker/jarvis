---
name: plan-dependent-steps
description: Plan a JARVIS objective as the fewest steps that can each be accepted alone. For the planner role.
---
1. **Check readiness.** Read the files the objective names. If it contradicts the code or itself, say so in the affected step's body and take the narrower reading.
2. **Split only at a contract.** A new step is justified when something later depends on it being right, and it can be tested without the later part. Splitting by file, by layer, or into "code" and "tests" is not justified. One step is a good answer when nothing depends on anything.
3. **Honour stated order.** When the objective says that one part must be accepted before another is built, those are separate steps and the later one lists the earlier in `parents`.
4. **Make each body stand alone.** The maker sees only its own step. Copy the exact names, signatures, limits, messages and exit codes it needs. Name the modules of earlier steps it must import rather than rebuild.
5. **Write acceptance as checks.** Each line names an input and the observable result. Give every new boundary at least one case that must be refused, and reuse existing tests where they already cover the behaviour.
6. **Compare back.** Every requirement of the objective must appear in exactly one step. Add nothing the objective does not ask for.
