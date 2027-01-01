# Feature Specification: a memory that is used, and a loop that needs less help

**Created**: 2027-01-01 | **Status**: built, see [STATE](../../docs/STATE.md) | **Input**: the owner's authorisation of JARVIS-003 XL and the proposals at the end of JARVIS-002 in [MIRROR](../../docs/MIRROR.md)

Written after the harness part and while the memory part was being built, so it records decisions and does not claim to have come first.

## User Scenarios & Testing

### User Story 1 - What was learned is there when it matters (P1)
A worker starts a task. Without asking, it is given the few facts from earlier accepted work that bear on it, and nothing else.
**Independent Test**: accept one task that teaches something, restart everything, run a second one and read what its worker was told.
1. **Given** a lesson from accepted work, **When** a related task starts in another process, **Then** its prompt holds the lesson, its id and whether it was confirmed.
2. **Given** no contract for a step, **When** the step would start, **Then** it does not.

### User Story 2 - The owner can trust and correct it (P1)
The owner can see where a fact came from, correct it, release it to another project, or erase it for good.
**Independent Test**: correct, share and delete one record, and look for its text in every file of the state.
1. **Given** a shared copy, **When** its source is corrected or deleted, **Then** the copy is no longer shown.
2. **Given** a deleted record, **When** the same fact is offered again, **Then** it is refused.

### User Story 3 - Projects stay apart (P1)
**Independent Test**: with the credentials of another project, try every route on a record of the first.
1. **Given** a record of project A, **When** project B reads, searches or changes it, **Then** it is told that there is no such record.
2. **Given** a private record, **When** a worker of the same project searches, **Then** it is not shown.

### User Story 4 - Anyone finds their way cold (P2)
A model or person without history answers a question about the repository from the entry file and at most a few more.
**Independent Test**: the same questions to fresh sessions on the structure before and after.

### User Story 5 - It improves itself, with less help (P2)
Findings that did not block are kept. Once confirmed they become objectives, one at a time, and a stopped step goes on from its own work.
**Independent Test**: a confirmed improvement is submitted once, built, checked and accepted without a manual step in between.

### Edge Cases
- Two records say nearly the same, or contradict each other. Only a reader can tell, so pairs are proposed and nothing merges by itself.
- A crash between acceptance and learning, or halfway through an erasure. Both are finished later.
- A checker calls a record wrong. Workers stop seeing it at once; a person decides.

## Requirements
- **FR-001** Five layers of context, one entry file under 60 lines, one contract per project and stage.
- **FR-002** Records carry kind, project, evidence, status, revision and who changed them last.
- **FR-003** Scope comes from the credential and is applied before any text is compared.
- **FR-004** A lesson counts as confirmed only after another objective or a person confirmed it.
- **FR-005** Sharing needs the owner, a confirmed record and named projects.
- **FR-006** Deletion erases text, history, shared copies and merged records, and leaves a marker without text.
- **FR-007** Something that looks like a credential is never stored.
- **FR-008** Hermes stays the only owner of tasks. Memory holds no task state.
- **FR-009** Memory never enters this repository, and the export refuses to write inside one.

## Success Criteria
- **SC-001** On questions written by someone who did not see the ranking, the right record is found at least three times as often as by the ten newest lessons.
- **SC-002** A cold session answers the same questions as correctly with at least a quarter fewer input tokens.
- **SC-003** Contract and memory together stay under 2,500 tokens per step, before the task and the code.
- **SC-004** No route of one project returns anything of another.

## Assumptions
- Workers' lessons come from code they may publish, so they may be shown to workers. What a person writes is private unless they say otherwise.
- One owner. Several people with separate personal memories are not needed.
