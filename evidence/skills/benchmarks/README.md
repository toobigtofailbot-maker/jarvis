# Matched skill comparisons, 2027-01-01

Same model answering the same tasks with and without one skill, in Codex CLI 0.180.0 (its default model, medium effort), with
shell, web search, apps, plugins and multi-agent tools turned off. Each answer was run in a container with no network. Tasks
and harness were committed before the runs (`9ea1d24`). Per-run numbers are in `context7.json` and `ponytail.json`, the
generated code in `answers/`. Transcripts are not committed.

The checks were tightened after review, and every saved answer was run again: a script must import its library, a hidden test
must reach its last line, and the `retry` test fails if an exception is swallowed. No result changed.

`run.py` now starts Codex in the signed-in worker home, so a rerun does not carry the following over. Not isolated: the CLI still loaded the machine owner's personal `AGENTS.md` from its home folder, in both arms. The only tool
calls besides Context7 lookups were, in the Context7 arm, MCP resource listing (26) and reads of Context7's own resources (14).

## Context7: code against recently changed libraries (8 tasks, 2 repeats)

| | without | with |
| --- | --- | --- |
| Scripts that ran and printed the right output | 6/16 | 13/16 |
| Input tokens, all runs (of which cached) | 168,601 (120,484) | 1,355,424 (1,226,110) |
| Uncached input tokens | 48,117 | 129,314 |
| Output tokens | 4,595 | 7,672 |
| Wall-clock seconds, summed | 180 | 446 |

- All 10 misses without it were in `mcp` (6 runs: `mcp.server.fastmcp` no longer exists in 2.x), `huggingface_hub` (2 runs:
  `httpx` is not installed with 2.9.0) and `textual` (2 runs: printed `Pressed 1 times`, not the count asked for).
- All 3 misses with it made no Context7 lookup. In the transcripts looked at, the model listed MCP resources, said Context7
  was unavailable and returned comments only. The 13 runs that did look something up all passed. So a configured server does
  not mean a run uses it.
- It cost about 2.7 times the uncached input and 2.5 times the time.
- `pandas` and `pydantic-ai` passed in both arms, so it only added cost there. `fastmcp` passed 2/2 without it and 1/2 with it
  (one of the no-lookup runs).

## Ponytail: small functions with hidden tests (6 tasks, 2 repeats)

| | without | with |
| --- | --- | --- |
| Passed the hidden test | 11/12 | 10/12 |
| Non-blank, non-comment lines | 247 | 218 |
| Input tokens | 118,678 | 128,374 |
| Output tokens | 2,424 | 2,460 |

No measured gain: 12% fewer lines, about the same output tokens, slightly more input, and no better pass rate. All three
failures are `csv-line`, where the answer hands the work to `csv.reader`, which returns `[]` for an empty line and the test
wants `['']`. The task did not say which it wanted. Leaving that task out, both arms passed 10/10.

## What this does not show

- The Context7 tasks were picked to hit recently changed APIs, which favours it. It says nothing about how often real work does.
- Neither arm could run code or read the installed package. A session that can do both may fix these errors without Context7.
- One model, few tasks, two repeats. Treat the differences as direction, not size.
- A run with no code counts as not passed, and its tokens and time are included.
- Ponytail was pasted into the prompt. This tests its text on one-function tasks, not its effect on a long session.

## Recommendation

- Context7: call it before writing against a library whose major version is newer than the model knows, or after a failure that
  looks like a changed API. Do not call it for every task. Check that the call happened.
- Ponytail: keep it where it is, but claim no saving from this.

## Continuous discovery (PR 10's router, checked the same day)

- In the code, the prompt hook (`route.py --hook`) names installed skills the registry does not know, up to five per prompt.
  Routing by hand does not. Running the hook command by hand with a test prompt named two that had just appeared.
- Checking pinned sources for new revisions (`route.py --discover --upstream`) did not run by itself at the time. Its output is in
  `discovery.txt`: of 19 sources, 12 had moved, 2 partly, 5 were unchanged.
- The hooks had not been seen to fire when this was checked; Claude Code desktop has fired them since (`docs/SKILL_ASSESSMENT.md`).
