# Implementation Plan: JARVIS-003

**Spec**: [spec.md](spec.md)

## Technical Context
Python 3.14 standard library, SQLite FTS5 (in the pinned image), Markdown files, the existing gateway and runner. No new dependency.

## Rules check
| Rule in [AGENTS](../../AGENTS.md) | How it holds |
|---|---|
| No second task store | `improve.py` keeps nothing: the event id is the record's id and revision, Hermes answers the rest |
| Standard library only | yes |
| Public repository | memory lives in the runtime's Docker volume |

## Research, decided
| Question | Decision | Alternatives looked at |
|---|---|---|
| Where do records live? | One Markdown file per record, owned by the gateway | Hermes' own memory: 2,200 and 1,375 characters, no provenance, no project scope, all of it loaded each time. A table: nobody can open it |
| How are they found? | BM25 over the visible records, built per question | The ten newest, as before; plain word overlap; model2vec embeddings. Measured in `evidence/jarvis-003/retrieval.json` |
| How are duplicates merged? | A person merges proposed pairs; checkers confirm or dispute | Automatic merging: word overlap cannot tell a contradiction from a repetition |
| Where do contracts live? | `context/<project>/<stage>/CONTEXT.md`, read from the trusted checkout | In the prompts inside `runner.py`, as before |

## Structure
`jarvis/memory.py` (records), `context.py` (contract and memory per job), `recall.py` (command line), `improve.py` (self-improvement), routes in `gateway.py`, `context/`, `CONTEXT.md` files, `_tools/links.py`.

## Complexity Tracking
| More than the minimum | Why |
|---|---|
| A credential for the owner | Personal records and releases between projects must not hang on any one project's operator |
| A tombstone after deletion | Otherwise the next worker would teach the same fact again |
