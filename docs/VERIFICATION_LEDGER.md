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
| B04 crash and unknown effects | partial | Killed before and after the native effect, 5 kills under load, 40 events, at most 1 copy (`Crash`). Live: the runner was killed during a real job; the worker ended with it, nothing was invented or duplicated, the work was done again and later accepted (`t_63ba46c1`). A computer restart lost no task or record. Quota refusal from the real provider was met and handled as "come back later". | Expired login and network partition against the real provider. The runtime does not start by itself after a restart |
| B05 isolation | partial | In containers: separate users, workspaces, secrets and networks, with negative tests (`Isolation`). For real Codex workers: its Windows sandbox runs as another OS user and is proven, before every run, unable to read control tokens. On native Linux (hosted CI) the gateway also has no route out. | One Codex sandbox user serves all projects on this workstation. Per-project OS users need the dedicated server. |
| B06 scoped retrieval | partial | Lessons are stored and recalled per project; other projects see none (`Authority`). Corrections, replacements and deletions can be previewed from exported files (`tests/test_reconcile.py`, built by `t_d0063d8c`) | Semantic retrieval, applying a correction to the live store, accuracy set |
| B07 budget and charge mode | partial | Caps hold under concurrent reservations; no cap means no worker; API-key logins refused; API keys removed from the worker environment. Since `f09c222` the remaining subscription quota is read before every real job and the runner pauses at 95% or when included use ends (`test_quota_is_the_fullest_window_and_unknown_is_not_zero`, `test_a_job_starts_only_with_subscription_room_and_a_reservation`; live readings in `evidence/jarvis-002/allowance-readings.json`) | A running job cannot be stopped at the limit |
| B08 same skill on both runtimes | partial | One objective-delivery skill, byte-identical for both hosts. Real Codex workers opened every skill offered to them, in all 88 receipts of the four runs (`evidence/jarvis-002/pilots.json`, `worker_skills`) | Measured benefit: there is no run without skills to compare with |
| B09 backup and restore | partial | Online backup restored into an empty stack (`test_zz_backup_restores_into_an_empty_stack`) | Encrypted, on another host, with measured RPO and RTO |
| B10 24 h soak | not started | | Needs the dedicated server |
| B11 official unattended accounts | partial | Codex: 97 worker jobs of JARVIS-002 ran unattended on a ChatGPT subscription, with the login type checked before each. The allowance was read before the last 84 (`evidence/jarvis-002/allowance-readings.json`); the first 13 ran on `491ce1a`, which had only a job cap; no paid credits exist on the account | Claude Code: standalone CLI is not signed in, and this host cannot isolate it |
| B12 independent monitor | not started | `/healthz` exists; hung workers time out and expired claims return to the queue. The objective that should build the evaluator (`t_8109083b`) was not accepted | External watchdog and notification |
| B13 unfamiliar briefs | not started | | |
| B14 research comparison | not started | | |
| B15 architecture synthesis | not started | | |
| B16 cross-project reuse | not started | Only the negative half: nothing crosses projects by default | |
| B17 native portfolio | partial | One board per project, priorities, dependencies, exclusive claims (`Lifecycle`). In three real objectives no dependent step started before its parent was accepted (`order_violations` is empty in every export) | Fairness between several busy projects |
| B18 full model-led lifecycle | partial | Two real objectives went from goal to accepted head: planned by a model into two dependent steps, built, checked, repaired, accepted step by step and as a whole (`t_6216d42c`, `t_d0063d8c`). Failure paths with a scripted worker (`test_1`–`test_9`). | Doing it without the operator: each needed three continuations. One more objective was not accepted after the same number |
| B19 skill improvement on holdout | not started | | |
| B20 owner channel and autonomy | not started | | |
| B21 capability search and denial | partial | Search by need; unknown, foreign, altered, revoked, over-scope and over-cost are refused (`capability`) | Blind query set and recall score |
| B22 research providers compared | not started | | |
| B23 discovery saturation | not started | Alternatives are recorded per need, without a saturation measure | |
| B24 deferred tool schemas | not started | | |
| B25 hierarchy against baseline | partial | One matched pair was run (Runs A and B, `evidence/jarvis-002/pilots.json`): neither was accepted, 22 jobs against 5 | A result. The pair is inconclusive, its brief favours several steps |
| B26 rotate, revoke, restore | partial | Token rotation, digest change, disable, permanent revocation, restore from lock with re-screening, cancel and resume | Drill on a second host |

Free-model delegation (`jarvis.delegate`, not a B gate): the send screen, provider preflight, route check, receipts, disable and revoke are shown against a scripted router (`test_delegate`). Against the real 0.16.93 image: the MCP protocol and version check work, and admission is refused while the router has no model list. The provider check there predates that rule. On the owner's workstation at `479c31d` (the head before this change was rebuilt on main), admission passed and Groq, Cloudflare and four of six OpenRouter free models answered; Gemini's free tier was refused by Google. No native-token saving has been measured. That zero is charged rests on the accounts having no payment method or credits, which the code cannot read.

## What a pass does not prove
- Tests share a process with the code they test. A hostile change could fake a pass, so altered tests are named to the checker, core files are off limits to workers, and a person merges.
- Codex commands can read Codex's own login file. They have no network, so the file cannot be sent, but text from it could end up in a change. The checker and the secret scan are the remaining guards.
