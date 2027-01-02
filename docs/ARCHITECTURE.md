# Hermes-first architecture
Ingress auth -> transactional deduplication and durable intent -> exclusive Hermes API bridge -> native Hermes portfolio (sole task owner) -> objective dispatcher -> isolated worker CLI / capability tool -> evidence -> exact-head checker -> native outcome. Scheduler submits through ingress. Registry holds capability metadata, state, provenance, scoped activation and release alerts, not task lifecycle. Budget ledger knows reservations and charges, not plans. Dashboard is projection. No Paperclip authority duplication.

## Security boundaries
One control service Unix identity with its own state stores. Per-project worker UIDs, isolated home/worktree, mount explicit paths, no raw shared DB, docker socket, other board env or shared credentials. Read-only verification separate user and independent evidence snapshot. Project identity derived from authenticated channel/credential, never caller text. Capability execution resolves exact pinned artifact, schema, project/purpose, egress, credential reference, cost. Secret broker injects minimal env or scoped API proxy, never logs secrets. Worker network denied by default except allowlisted authorized hosts. Separate existing trading server. Shared knowledge export typed, scrubbed and lineage-preserving; no raw cross-project transcripts.
## Ingress
Unique (project, source, stable event ID), canonical payload digest; differing payload same ID conflict. Persist intent before API call; use remote idempotent key, query exact native task mapping after timeout; no duplicate creation, no replay on unknown; only authenticated service can reconcile. Prior 10/10 duplicate native race motivates exclusive gateway and native bypass denial. This local prototype models the intent/claim/receipt state only; native adapter must supply trustworthy receipts, proof of remote absence and bounded retries. SQLite is control metadata, never alternate task queue.
## Implementation repository
jarvis/ control reference; tests/ local tests; docs/ decisions, scope and roadmap; configs project-only; skills progressive load; .github/ deterministic CI template; runtime state outside Git. Context follows ICM, see [CONTEXT](../CONTEXT.md); memory is described below.
## Memory
The gateway owns it, as it owns Hermes' state: one Markdown file per record in the control volume, where no worker and no other container can read. Five shelves: `personal`, `shared`, and per project `project`, `operational` and `learning`.

| Step | Who | Rule |
|---|---|---|
| learn | the gateway, after an acceptance | the checker's lesson, and findings that did not block, tagged `improvement`; both start as `candidate` |
| confirm or dispute | a checker, for exactly the words it was shown; another objective is needed to confirm, with an accepted commit in front of it, or a person | a disputed record is hidden from workers until a person decides; an improvement that no longer applies is `resolved` |
| find | any role but `ingress` | the credential's scope first, then BM25 over what is left; nothing is indexed ahead of a question |
| load | the runner | only the shelves, number of records and tokens that the step's contract names |
| correct, merge, verify, delete | the project's operator | by revision, so a late change is refused; deletion erases text, history, shared copies and merged records |
| release to another project | the owner's credential only | a confirmed record, named projects; the copy disappears when the source changes |

Workers see `tier: open` records only, because what they read can end up in a public commit. Lessons are open, since they come from code; what a person writes is private unless they say `--open`. Hermes' own memory is not used: it has no provenance or project scope and loads everything each time.

`python -m jarvis.improve` submits confirmed improvements as objectives, one at a time, through the same ingress as everything else. Its work waits on a branch for a reviewer like any other.
## Self-building sequence
0 local build (now); 1 core guarded Hermes adapter and identity; 2 official worker CLI with resumable receipts; 3 Hermes dispatches a simple self-improvement objective and reviews separately; 4 autonomous routine backlog, capability scout and reports; 5 controlled deployment and self-improvement experiments with exact policies. The running system can propose core revisions in branch but cannot alter its own production authority or verifier without independent test/rollback. Success measured by completed accepted objectives per allowance and reduced manual handoffs.
