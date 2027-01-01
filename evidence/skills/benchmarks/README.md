# Matched skill comparisons, 2027-01-01

Same model answering the same tasks with and without one skill, in Codex CLI 0.180.0 (its default model, medium effort) with no
shell, web, apps or plugins. Each answer was run in a container with no network. Tasks and checks were committed before the runs
(`tasks.py`, `run.py`). Per-run numbers are in `context7.json` and `ponytail.json`. Transcripts are not committed.

## Context7: code against recently changed libraries (8 tasks, 2 repeats)

| | without | with |
| --- | --- | --- |
| Scripts that ran and printed the right output | 6/16 | 13/16 |
| Input tokens, all runs (of which cached) | 168,601 (120,484) | 1,355,424 (1,226,110) |
| Uncached input tokens | 48,117 | 129,314 |
| Output tokens | 4,595 | 7,672 |
| Wall-clock seconds, summed | 180 | 446 |

- Every miss without it was an API that had changed: `mcp` 2.x (`FastMCP` renamed), `huggingface_hub` 2.x (no `httpx`), a
  `textual` behaviour.
- All 3 misses with it were runs where the model did not find the Context7 tools, so it returned no code. The 13 runs that did
  call Context7 all passed. So the server being configured does not mean a run uses it: 3 of 16 did not.
- It bought correctness with about 2.7 times the uncached input and 2.5 times the time. On the three tasks the model already
  got right without it (`fastmcp`, `pydantic-ai`, `pandas`), it added cost and nothing else.

## Ponytail: small functions with hidden tests (6 tasks, 2 repeats)

| | without | with |
| --- | --- | --- |
| Passed the hidden test | 11/12 | 10/12 |
| Non-blank, non-comment lines | 247 | 218 |
| Input tokens | 118,678 | 128,374 |
| Output tokens | 2,424 | 2,460 |

No measured gain: 12% fewer lines, no fewer output tokens, slightly more input, and no better pass rate. All three failures are
the same case in `csv-line` (the answer handed the work to `csv.reader`, which returns `[]` for an empty line where the task's
test wants `['']`), in both arms.

## What this does not show

- The Context7 tasks were picked to hit recently changed APIs, which favours it. It says nothing about how often real work does.
- Neither arm could run code or read the installed package. A session that can do both may fix these errors without Context7.
- One model, few tasks, two repeats. Treat the differences as direction, not size.
- Ponytail was pasted into the prompt. This tests its text on one-function tasks, not its effect on a long session.

## Recommendation

- Context7: call it before writing against a library whose major version is newer than the model knows, or after a failure that
  looks like a changed API. Do not call it for every task. Check that the call happened.
- Ponytail: keep it where it is, but claim no saving from this.

## Continuous discovery (PR 10's router, checked the same day)

- Runs on every routed prompt: installed skills missing from the registry are named. It found two that had just appeared.
- Does not run by itself: checking pinned sources for new revisions (`route.py --discover --upstream`). By hand it showed 14 of
  19 sources moved or partly moved.
- Neither host has yet been seen to fire the hooks itself.
