# Verification ledger B01–B26

Status words, used the same way everywhere:
- **verified**: done, with deterministic evidence and a separate reviewer.
- **awaiting live**: built and tested, but the named live condition has not been met.
- **partial**: some of the acceptance text is shown, the rest is named.
- **blocked**: needs something outside this repository, named.
- **not started**.

Evidence names are test names; `python scripts/verify.py` reruns all of them. "Scripted worker" means no model was involved.

| ID | Status | Shown | Not shown |
|---|---|---|---|
| B01 exactly-once ingress | verified over HTTP | Native Hermes alone duplicated 10 of 10 rounds. Behind the gateway, 300 concurrent submissions from 5 processes made 1 task; conflicting payloads, archived events and a lost ledger do not duplicate (`Ingress`). Workers cannot reach the native database (`Isolation`). | A real chat channel in front of the gateway |
| B02 real maker | partial | Real Codex workers built the status report (`t_3d36e07b`) and two accepted objectives (`t_6216d42c`, `t_d0063d8c`), each in its own worktree and limited to the files it may change. Separate worktree, renames, links, submodules, nested repositories and hostile Git settings tested with a scripted worker (`test_4`, `test_7`) | A second real provider. The runner does not open pull requests; a person merges. |
| B03 independent reviewer | partial | Maker and checker are different credentials; self-review, stale head and missing tests are refused (`Lifecycle`). `main` is protected by an active GitHub ruleset without bypass: pull request, squash only, up-to-date `unit`, `runtime` and `secrets` (read back 2026-12-31) | A checker from another provider. The ruleset asks for no native approval, so the independent review stays a rule, not a lock |
| B04 crash and unknown effects | partial | Killed before and after the native effect, 5 kills under load, 40 events, at most 1 copy (`Crash`). Live: the runner was killed during a real job; the worker ended with it, nothing was invented or duplicated, the work was done again and later accepted (`t_63ba46c1`). A computer restart lost no task or record. Quota refusal from the real provider was met and handled as "come back later". | Expired login and network partition against the real provider. Containers now carry a restart policy, not yet seen through a real computer restart |
| B05 isolation | partial | In containers: separate users, workspaces, secrets and networks, with negative tests (`Isolation`). For real Codex workers: its Windows sandbox runs as another OS user and is proven, before every run, unable to read control tokens. On native Linux (hosted CI) the gateway also has no route out. | One Codex sandbox user serves all projects on this workstation. Per-project OS users need the dedicated server. |
| B06 scoped retrieval | partial | The credential's scope is applied before any text is compared; correction, deletion down to the database file, and another project's refusal on every route (`Memory`, `tests/test_memory.py`). 58 questions written without sight of the ranking: right record found for 66%, 17% with the ten newest as before (`evidence/jarvis-003/retrieval.json`) | A set from real use, and whether answers built on a record are right. 59 records is small |
| B07 budget and charge mode | partial | Caps hold under concurrent reservations; no cap means no worker; API-key logins refused; API keys removed from the worker environment. Since `f09c222` the remaining subscription quota is read before every real job and the runner pauses at 95% or when included use ends (`test_quota_is_the_fullest_window_and_unknown_is_not_zero`, `test_a_job_starts_only_with_subscription_room_and_a_reservation`; live readings in `evidence/jarvis-002/allowance-readings.json`) | A running job cannot be stopped at the limit |
| B08 same skill on both runtimes | partial | One objective-delivery skill, byte-identical for both hosts. Real Codex workers opened every skill offered to them, in all 88 receipts of the four runs (`evidence/jarvis-002/pilots.json`, `worker_skills`) | Measured benefit: there is no run without skills to compare with |
| B09 backup and restore | partial | Online backup restored into an empty stack (`test_zz_backup_restores_into_an_empty_stack`). Done once with the live runtime's backup on 2027-01-01, on the same host: all 24 tables identical | Encrypted, on another host, with measured RPO and RTO |
| B10 24 h soak | not started | | Needs the dedicated server |
| B11 official unattended accounts | partial | Codex: 97 worker jobs of JARVIS-002 ran unattended on a ChatGPT subscription, with the login type checked before each. The allowance was read before the last 84 (`evidence/jarvis-002/allowance-readings.json`); the first 13 ran on `491ce1a`, which had only a job cap; no paid credits exist on the account | Claude Code: standalone CLI is not signed in, and this host cannot isolate it |
| B12 independent monitor | not started | `/healthz` exists; hung workers time out and expired claims return to the queue. The objective that should build the evaluator (`t_8109083b`) was not accepted | External watchdog and notification |
| B13 unfamiliar briefs | not started | | |
| B14 research comparison | not started | | |
| B15 architecture synthesis | not started | | |
| B16 cross-project reuse | partial | The owner can release a confirmed record to a named project, which then finds it; the copy disappears when the source is corrected or deleted (`Memory.test_a_shared_copy_lives_as_long_as_its_source_says_the_same`) | A real second project, and a measured gain in time or quality |
| B17 native portfolio | partial | One board per project, priorities, dependencies, exclusive claims (`Lifecycle`). In three real objectives no dependent step started before its parent was accepted (`order_violations` is empty in every export) | Fairness between several busy projects |
| B18 full model-led lifecycle | partial | Two real objectives went from goal to accepted head: planned by a model into two dependent steps, built, checked, repaired, accepted step by step and as a whole (`t_6216d42c`, `t_d0063d8c`). Failure paths with a scripted worker (`test_1`–`test_9`). | Large objectives without the operator: each of these needed three continuations, and one more was not accepted after the same number. Two small ones that came from memory were accepted in JARVIS-003, the first with no manual step, the second with one (`evidence/jarvis-003/REPORT.md`) |
| B19 skill improvement on holdout | partial | The review rule was chosen by 72 real reviews of frozen commits, with the criterion fixed before the last wording ran (`evidence/jarvis-003/review-rule.json`). SkillOpt's gate agrees with the choice | Six commits, no holdout beyond them, one provider |
| B20 owner channel and autonomy | not started | | |
| B21 capability search and denial | partial | Search by need; unknown, foreign, altered, revoked, over-scope and over-cost are refused (`capability`) | Blind query set and recall score |
| B22 research providers compared | not started | | |
| B23 discovery saturation | not started | Alternatives are recorded per need, without a saturation measure | |
| B24 deferred tool schemas | not started | | |
| B25 hierarchy against baseline | partial | One matched pair was run (Runs A and B, `evidence/jarvis-002/pilots.json`): neither was accepted, 22 jobs against 5 | A result. The pair is inconclusive, its brief favours several steps |
| B26 rotate, revoke, restore | partial | Token rotation, digest change, disable, permanent revocation, restore from lock with re-screening, cancel and resume | Drill on a second host |

## What a pass does not prove
- Tests share a process with the code they test. A hostile change could fake a pass, so altered tests are named to the checker, core files are off limits to workers, and a person merges.
- Codex commands can read Codex's own login file. They have no network, so the file cannot be sent, but text from it could end up in a change. The checker and the secret scan are the remaining guards.
