# Round two: ICM pilot and what still has to run

Plan and decision rule: [PLAN.md](PLAN.md). One run per arm, so this is a pilot and changes no rule.

## ICM as a way of reading: admit a skill into the runtime registry (medium)

| Arm | Accepted | Total tokens | Seconds | Tool calls |
| --- | --- | --- | --- | --- |
| none (`AGENTS.md`, `CLAUDE.md` removed) | yes, 8/8 | 126,642 | 293 | 15 |
| icm (index first, open what the task touches) | yes, 8/8 | 130,233 | 234 | 16 |
| full (read all of `docs/` first) | yes, 8/8 | 231,467 | 256 | 35 |

- Reading everything first cost 78% more tokens than the ICM way and changed no check. That is the direction ICM claims.
- The ICM instruction cost about the same as no instruction. The repository's headings may already serve as the index.
- All arms passed, so by the plan this objective cannot rank quality. Replace it with a harder one before repeating.
- Not covered by the checks: only the `full` run removed the skill's `allowed-tools` line, which can pre-approve `Bash` and
  `Write` in development sessions. One other run pointed it out. That may be a quality difference; one run cannot tell.
- Every subagent also loads this session's `CLAUDE.md`, so `none` was not fully without direction.

## Needs the owner's computer

| What | State |
| --- | --- |
| FreeLLMAPI: native drafting against delegate-then-check | `python local_freellmapi.py` from the admitted checkout (FreeLLMAPI running, Codex signed in). Prepared, **not run**: it was only syntax-checked. |
| TokenEconomizer (MIT, `microsoft/TokenEconomizer` at `7cdeb26`) | The offline fixture trial runs with `python experiments/run.py` (Docker). It would switch off skills in repositories whose sessions do not read them. Measuring it on real session history is **not prepared**: its input handling has to be read first, and only JARVIS logs may go in. |
| Codex against Claude (execution routing), ICM and bundles on objectives that edit files | **Not prepared.** The unattended Codex worker is read-only; editing objectives need the runner. |
