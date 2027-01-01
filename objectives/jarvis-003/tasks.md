# Tasks: JARVIS-003

**Input**: [spec.md](spec.md), [plan.md](plan.md)

## Phase 1: Harness
- [x] T001 One text cleaner in `jarvis/clean.py`, used by `jarvis/report.py`, `jarvis/diagnostics.py`, `jarvis/reconcile_preview.py`
- [x] T002 Name parked and unplanned objectives in `jarvis/diagnostics.py`
- [x] T003 Keep a stopped step's work and feedback in `jarvis/runner.py`
- [x] T004 Blocking findings decide the verdict in `jarvis/runner.py`; wording chosen with `experiments/review_rule.py`
- [x] T005 Restart policy in `infra/compose.yaml`; wait for ended processes in `jarvis/worker.py`

## Phase 2: Foundation
- [x] T006 Records, scopes and search in `jarvis/memory.py`, tests in `tests/test_memory.py`
- [x] T007 Routes and the owner's credential in `jarvis/gateway.py`, `scripts/stack.py`

## Phase 3: User Story 1 (P1)
- [x] T008 [US1] Contracts in `context/`, loaded by `jarvis/context.py`, used in `jarvis/runner.py`
- [x] T009 [US1] Lessons, confirmations and improvements kept after acceptance in `jarvis/gateway.py`

## Phase 4: User Stories 2 and 3 (P1)
- [x] T010 [US2] Commands in `jarvis/recall.py`, export with `context/_templates/memory/`
- [x] T011 [US2] Erasure down to the ledger file in `jarvis/control.py`
- [x] T012 [US3] Negative tests for every route in `tests/native/test_native.py`

## Phase 5: User Story 4 (P2)
- [x] T013 [US4] `AGENTS.md`, `CONTEXT.md` and folder contracts, checked by `tests/test_context.py`
- [x] T014 [US4] Cold-start walk in `experiments/walk.py`

## Phase 6: User Story 5 (P2)
- [x] T015 [US5] `jarvis/improve.py`, test in `tests/e2e/test_objective.py`
- [x] T016 [US5] A real improvement from memory to acceptance; result in `evidence/jarvis-003/REPORT.md`

## Phase 7: Checks
- [x] T017 Retrieval benchmark in `experiments/retrieval.py`
- [x] T018 All suites, independent review, pull request; results for the exact head are in the pull request

Order: phases 1 and 2 first; stories 1 to 3 build on T006 and T007; story 4 stands alone; story 5 needs story 1.
