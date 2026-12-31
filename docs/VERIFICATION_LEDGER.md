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
| B02 real maker | partial | A real Codex worker wrote the owner status report in its own worktree, limited to two files (task `t_3d36e07b`). Separate worktree, renames, links, submodules, nested repositories and hostile Git settings tested with a scripted worker (`test_4`, `test_7`) | A second real provider. The runner does not open pull requests; a person merges. |
| B03 independent reviewer | partial | Maker and checker are different credentials; self-review, stale head and missing tests are refused (`Lifecycle`) | Branch protection: GitHub returns 403 for private repositories on the Free plan |
| B04 crash and unknown effects | partial | Killed before and after the native effect, 5 kills under load, 40 events, at most 1 copy (`Crash`). Quota refusal from the real provider was met and handled as "come back later". | Expired login and network partition against the real provider |
| B05 isolation | partial | In containers: separate users, workspaces, secrets and networks, with negative tests (`Isolation`). For real Codex workers: its Windows sandbox runs as another OS user and is proven, before every run, unable to read control tokens. On native Linux (hosted CI) the gateway also has no route out. | One Codex sandbox user serves all projects on this workstation. Per-project OS users need the dedicated server. |
| B06 scoped retrieval | partial | Lessons are stored and recalled per project; other projects see none (`Authority`) | Semantic retrieval, corrections, accuracy set |
| B07 budget and charge mode | partial | Caps hold under concurrent reservations; no cap means no worker; API-key logins refused; API keys removed from the worker environment | Reading remaining subscription quota: the CLI does not report it |
| B08 same skill on both runtimes | partial | One objective-delivery skill, byte-identical for both hosts | Measured benefit on a holdout |
| B09 backup and restore | partial | Online backup restored into an empty stack (`test_zz_backup_restores_into_an_empty_stack`) | Encrypted, on another host, with measured RPO and RTO |
| B10 24 h soak | not started | | Needs the dedicated server |
| B11 official unattended accounts | partial | Codex: all six pilot jobs ran unattended on a ChatGPT subscription, login type checked before each. Two earlier attempts failed (model unavailable, usage limit) and led to the pause behaviour | Claude Code: standalone CLI is not signed in, and this host cannot isolate it |
| B12 independent monitor | not started | `/healthz` exists; hung workers time out and expired claims return to the queue | External watchdog and notification |
| B13 unfamiliar briefs | not started | | |
| B14 research comparison | not started | | |
| B15 architecture synthesis | not started | | |
| B16 cross-project reuse | not started | Only the negative half: nothing crosses projects by default | |
| B17 native portfolio | partial | One board per project, priorities, dependencies, exclusive claims (`Lifecycle`) | Fairness between several busy projects |
| B18 full model-led lifecycle | partial | One real objective from goal to accepted head: planned, built, checked, sent back for a real defect, repaired, accepted, two lessons stored. Failure paths with a scripted worker (`test_1`–`test_9`). | More and larger objectives; this one was planned as a single task, so real decomposition into several tasks is unproven |
| B19 skill improvement on holdout | not started | | |
| B20 owner channel and autonomy | not started | | |
| B21 capability search and denial | partial | Search by need; unknown, foreign, altered, revoked, over-scope and over-cost are refused (`capability`) | Blind query set and recall score |
| B22 research providers compared | not started | | |
| B23 discovery saturation | not started | Alternatives are recorded per need, without a saturation measure | |
| B24 deferred tool schemas | not started | | |
| B25 hierarchy against baseline | not started | | |
| B26 rotate, revoke, restore | partial | Token rotation, digest change, disable, permanent revocation, restore from lock with re-screening, cancel and resume | Drill on a second host |

Free-model delegation (`jarvis.delegate`, not a B gate): the send screen, provider preflight, route check, receipts, disable and revoke are shown against a scripted router (`test_delegate`). Against the real 0.16.93 image: the MCP protocol and version check work, and admission is refused while the router has no model list. The provider check there predates that rule. On the owner's workstation at `ce0682c`, Groq and Cloudflare were admitted and answered; four small tasks were usable, two after edits, and no saving was measured. OpenRouter was sent public test prompts and has not answered. The send rule now also covers JARVIS source and context; that change is shown only against the scripted router.

## What a pass does not prove
- Tests share a process with the code they test. A hostile change could fake a pass, so altered tests are named to the checker, core files are off limits to workers, and a person merges.
- Codex commands can read Codex's own login file. They have no network, so the file cannot be sent, but text from it could end up in a change. The checker and the secret scan are the remaining guards.
