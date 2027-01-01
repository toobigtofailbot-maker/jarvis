# Implementation roadmap and milestone gates
Start now; estimates are sequencing, not hours promised. Owner's B01–26 verification remains mandatory at relevant maturity stage, no gate blocks initial repository creation.
| Milestone | Deliverable | Gates | Exit |
|---|---|---|---|
| M0 foundation (local done) | Git commit, docs, local tests, native configs, registry seeds | partial B01/05/07/21/26 | repeatable tests; no deployment |
| M1 guarded native runtime | pinned Hermes stable, gateway auth, ingress unique remote key, reconciliation, isolated worker identities | B01, B04, B05, B09, B17, B20 | concurrency/restart and cross-project raw read negative tests |
| M2 objective runner | direct CC/Codex CLI adapters, persistent session, worktrees, receipts, review/CI, quota | B02, B03, B07, B08, B11, B12, B18 | actual private auth, exact head and independent review; no paid fallback |
| M3 capability system | searchable scoped metadata, install sandbox, tests, report/export and revocation | B06, B08, B16, B19, B21, B23, B24, B26 | selected capability demonstrates consumer benefit without repeated approval |
| M4 engineering/self-build pilot | matched objective trials, autonomous planning and self-development routine | B13–15, B18, B19, B25 | objective accepted independently, quotas measured, fewer owner interventions |
| M5 isolated VPS operation | dedicated instance, backup & restore, metrics, safe connectors | B04, B09, B10, B12, B22, B26 | 24h realistic soak, real recovery, per-project identity, provider failure |
| M6 production scoped projects | one personal research project, then content/business/trading oversight only inside separate authorized scope | all relevant live gates | operational acceptance and ongoing monitor |
## Status, 2026-12-31
| Milestone | Status | Left |
|---|---|---|
| M0 foundation | completed and verified | |
| M1 guarded native runtime | partial: gateway, crash and container isolation tests pass locally and on hosted Linux | Provider outages (B04), per-project isolation of real workers (B05), restore on another host (B09), fairness between projects (B17), owner channel (B20) |
| M2 objective runner | partial: works with real Codex workers, survives a kill, reads the real allowance; `main` is protected | Claude Code worker |
| M3 capability system | partial: adopt, admit, revoke and restore work, one tool adopted and used | Search accuracy, sharing between projects, token savings |
| M4 self-build pilot | partial: two objectives of two dependent steps accepted, one not; the comparison with a single worker is inconclusive | Acceptance without operator continuations, a comparison that both sides can win |
| M5 isolated server | blocked by external prerequisite: a dedicated server | All of it |
| M6 production projects | not started | Follows M5 |

## Next strategic direction
The owner approved an accelerated JARVIS-003 XL roadmap on 2026-12-31: autonomous self-development, and early integration of the owner's other projects. It is recorded here as direction only. It is not planned in detail, not started and not part of JARVIS-002. Until it is scoped, the other projects stay isolated as before.

## When a dedicated server is justified
The owner's long-term choice is a dedicated AlphaVPS server, separate from the trading server. Do not recommend buying it before all of these hold:
1. At least two real objectives in a row are accepted without repairing the harness meanwhile. In JARVIS-002, Runs C and D were accepted on the same harness version `f09c222`. But Run C exposed a fault in the harness that was repaired on the branch meanwhile (`b95b52f`), and each run needed three continuations by the operator. Run A and Run B were not accepted.
2. The remaining gates that matter next need a server: a 24-hour soak (B10), recovery on another host (B09), a real network boundary and one operating-system user per project (B05), an independent monitor (B12).
3. The official unattended Codex login has been checked against the provider's current terms for a server, and a worker boundary for Linux exists (a cgroup per job, see [OPERATIONS](OPERATIONS.md)).
4. Memory, disk and processor use of a full day on the workstation is measured, so the size is chosen from numbers.

Then tell the owner: the recommended configuration, the monthly cost at that date, the purpose, and what is ready to deploy. Status 2026-12-31: the second holds, the first, third and fourth are not met, so nothing should be bought.

## B01–B26 acceptance mapping
| ID | Milestone | Acceptance / evidence |
|---|---|---|
| B01 | M1 | 100 identical concurrent channel events map to exactly one native task; changed payload collision; archived retention, bypass impossible |
| B02 | M2 | real maker CLI different worktree, scoped diff incl renames/symlinks/submodules, remote PR CI |
| B03 | M2 | independent reviewer identity, forged/stale receipt denied, exact remote base/head CAS and branch protection |
| B04 | M1/M5 | kill before/after remote effect/response; reconciliation no duplicate; real 429/401/expiry/network partition and recovery |
| B05 | M1 | separate Unix/project identities, negative raw DB/path/process/secret access; no same UID/shared credential; authenticated channel identities |
| B06 | M3 | real scoped semantic retrieval before cache/index, corrections/deletion/backup; gold set accuracy and grounding |
| B07 | M2 | actual account charge mode and quota, atomic budget/concurrent reservations, over-cap, no unapproved paid fallback |
| B08 | M2/M3 | exact pinned skill invoked across supported runtimes; startup order, privilege unchanged, holdout benefit |
| B09 | M1/M5 | independent host encrypted restore, watermark unknown remote effects; measure RPO/RTO |
| B10 | M5 | 24h idle and realistic mixed workload, CPU/RSS/IO/disk/steal with >=25% headroom |
| B11 | M2 | owner account official unattended auth/refresh, small real job for each CLI and actual usage vs billing; presently blocked on dedicated runner |
| B12 | M2/M5 | independent monitor detects hung/expired runner and notifies, restart and quota contention |
| B13 | M4 | 3 real unfamiliar briefs, hidden requirements and blind source/coverage review |
| B14 | M4 | matched native vs research alternative, same corpus/quota, decision-changing sources and two stable focused passes |
| B15 | M4 | paired blinded architecture synthesis checks requirements, feasibility, scope, source |
| B16 | M3 | actual reusable claim and skill across project scopes; stale/deleted knowledge negative; measured time/quality |
| B17 | M1 | actual native multiple project fairness/dependencies/priorities; one task authority and no duplicate effects |
| B18 | M2/M4 | real model-led full lifecycle from goal to exact head, tests, CI, review and reusable knowledge |
| B19 | M3/M4 | skill improvement holdout quality/usage vs frozen baseline; rollback, no permissions expanded |
| B20 | M1/M5 | real owner channel UX, routine autonomy, material alerts and account scopes; track owner touches |
| B21 | M3 | blind capability queries, precise scope, deny stale/unknown/overbudget; recall score |
| B22 | M5 | same authorized corpus across official API/local/managed, accuracy coverage latency cost rights |
| B23 | M3 | family denominator + independent sources, saturation bounded; evidence of missed candidates |
| B24 | M3 | actual prompt tokens and schema recall deferred vs eager with model/latency held constant |
| B25 | M4 | matched baseline vs hierarchy with equal budget/acceptance/rework/quality/wall time |
| B26 | M3/M5 | rotate token, disable/revoke, changed digest deny, cancel/resume/restore audit and budget |
Status of each row is in [VERIFICATION_LEDGER.md](VERIFICATION_LEDGER.md).
