# JARVIS master skill registry
**Version:** 1.0 candidate baseline • **As of:** 2026-12-30 • **Status:** Baseline as received. Section 8 says what is true now and wins where they differ.

## 1. Evidence and status
JARVIS PR [#1](https://github.com/toobigtofailbot-maker/jarvis/pull/1) was open/draft at the read-only snapshot of head `0abcece7aaef4683c33924748b315b6bd3f3197a`. The machine-generated [engineering manifest](https://github.com/toobigtofailbot-maker/jarvis/blob/0abcece7aaef4683c33924748b315b6bd3f3197a/config/engineering_capabilities.json) reports **37 installed skill entries** (1 project-scoped, 36 user-scoped), **1 active runtime tool** (Ruff), **5 deferred tool/pack candidates**. Eight installed entries have matching reported host folder hashes (objective-delivery, six Ponytail skills, security-review); 29 have differing hashes. A difference can be legitimate host adaptation; it is not proof of a defect. No fresh direct filesystem scan or per-skill invocation telemetry was accessible. Reported actual usage of Ruff is an 8/8 seeded-defect fixture compared with 5/8 pyflakes and 1/8 syntax checking; not a general quality or token benchmark. No other skill has an observed JARVIS utilization receipt in this snapshot. This does not imply it was not used. The final return may supersede this exact-head snapshot.

**Historical evidence:** Side20 inventory, 2026-10-16, 55 user skills + 5 system skills on Karl's Windows Codex machine. Only three reported invoked in that historical smoke; exact identities not specified in supplied inventory. Status H below means historical filesystem evidence, not current JARVIS installation. Original WP and Ponytail provenance is unrecorded in current manifest. Recover exact originals from permitted installed folders or project sources; do not use a similarly named public repo as a substitute. Do not overwrite or globally alter user-level skills.

**Scope:** all named 55+5 historical skills, five Spec-Kit stages, icm-architect, objective-delivery, and selected skill packs, methods, optimizers and enabling tools from JARVIS waves. Non-skill entries are explicitly typed; generic business connectors and orchestration alternatives remain in broader Capability Registry, not duplicated here. Every proposed purpose/trigger and overlap is an operational classification, not a claim that unrecovered SKILL.md content was inspected. No measured savings are asserted without a matched test.

### Evidence levels/state
- D = discovered (documented/catalogued); H = historical inventory; I = current manifest reports installed files with digest, **utilization unverified**; V = directly observable host discovery and explicit invocation receipt; A = verified actual consumer outcome; P = promoted scoped use after positive and negative tests; X = rejected/superseded/disabled. A/P are separate from historical installation. In this snapshot Ruff is *reported* active/consumer-tested, not independently rerun. Repo presence of objective-delivery was directly fetched, but invocation remains unverified.
- Policy M = mandatory workflow obligation when applicable (not mandatory eager loading); C = conditional specialist; E = experimental evaluation; R = excluded from routine use. M entries with missing source must use a reviewed equivalent and note the gap, not invent a skill invocation. Future integration approved in principle for M/C after source/license/compatibility admission, not automatic global installation.
- CC = Claude Code; CX = Codex. Hm = Hermes. For currently installed skills CC/CX compatibility means recorded files, not a verified runtime invocation. For historical-only items CX historical; CC/Hm support unverified. Cross-host port requires exact revision and invocation/negative tests.
- Install method S (standalone): recover approved exact source/digest/license; materialize a repo-scoped copy through existing admission path. CC `.claude/skills/<name>/SKILL.md`, CX `.agents/skills/<name>/SKILL.md`; host-specific differences tracked. CC `/name` or task matching; CX `$name` or task matching. Hm: approved registry resolution and native skill loading in scoped worker environment; do not claim support without smoke. Existing personal copies are observations, not project-owned. Cloud CC may prioritize account/personal plugins or omit certain repo skills; check actual discovery.
- Install method B (built-in): use available host tool/skill catalog; record version and invocation, not copied files.
- Install method T (tool/plugin/optimizer): read exact pinned upstream installation docs, inspect scripts/permissions/license, install in disposable project environment and test real consumer, then activate scoped. Never install a whole plugin for a single redundant instruction.
- Install method M (method): adopt as a versioned instruction/pattern inside objective-delivery and domain context; no separate runtime unless proven necessary.
- **Impact legend:** expected effects in entries are directional hypotheses; actual usage unknown unless an explicit metric is stated. Quality, elapsed time, tokens and rework are measured independently. No percentage targets presented as observed improvements.

## 2. Mandatory routing and dynamic activation

| Stage | Required workflow obligations | Conditional specialist activation |
|---|---|---|
| Intake/preflight | objective-delivery; readiness, predraft, prompt optimizer, scoped ICM | Spec-Kit specify/plan/tasks for multi-component objective; doc-coauthoring for substantive docs |
| Design/build | test plan, Ponytail, accepted objective and authority | property tests, systematic debugging, simplifier, native specialists |
| Verify | post-patch validation, verification-before-completion, canonical evidence | targeted mutation, scanners, interface/spec checks |
| Review and integration | exact head, one-shot independent review for consequential scope, Ponytail review, PR reconcile | runtime authority and security specialist, cross-model second opinion only as needed |
| Handoff/learning | compact handoff, MIRROR, registry update if change | Ponytail debt/gain/audit, skill optimization pilot |

A single approved skill may fulfill several obligations **only if** the mapping is explicit and the actual checks and evidence are equivalent. No ritual double-loading. For example objective-delivery already routes many WP duties; recover historical skill definitions and implement explicit stage adapters rather than claim equivalence from name. Persist the selected list and invoked list separately; include skipped obligations and rationale. If a mandatory applicable skill is unavailable, use a named equivalent and preserve its test result; absence is not a reason to stop independent work.

## 3. Existing skill records (standalone and host built-ins)
All per-entry source metadata below is from the live 001 manifest when present, or the 55+5 historical inventory; source unrecorded is a documentation gap to resolve. `hosts_match` compares folder digest including supporting files, not semantic parity.

### objective-delivery
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** [JARVIS project skill](https://github.com/toobigtofailbot-maker/jarvis/blob/0abcece7aaef4683c33924748b315b6bd3f3197a/.claude/skills/objective-delivery/SKILL.md); revision versioned with the repository; license project.
- **Purpose/trigger:** End-to-end objective workflow. Activate: Every nontrivial objective, resume, close.
- **Install/activate:** S (already project-controlled) — CC/CX reported files; Hm port test required. 
- **Dependencies/overlap:** WP bundle; one overarching router. **Expected quality/context impact:** Short scoped instructions reduce redundant process; verify actual acceptance. Actual token benefit unknown.
- **Evidence:** manifest scope project; claude-code SHA-256 `dcf9506a6ef17c333d6d1a348f3cf9bf4518771c91706bc7f2c1aec3d8bcac94`; codex SHA-256 `dcf9506a6ef17c333d6d1a348f3cf9bf4518771c91706bc7f2c1aec3d8bcac94`; host folders match. No invocation receipt inspected.

### wp-predraft-inspector
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Inspect objective and evidence before authoring. Activate: Before nontrivial objective spec.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** Spec-Kit, objective-delivery. **Expected quality/context impact:** Avoid wrong assumptions and rework. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `a759a92c694c5b8c54ace8097ba97e1bb77caf7a7986c05eedfe6632749969b9`; codex SHA-256 `c009e5a8bade04028832edfca9228b8883bf64a1e55cebfc6950beed6b69cea2`; host folders differ. No invocation receipt inspected. Manifest note: Written for the trading repositories; its intent is covered by objective-delivery here.

### wp-minimum-test-plan
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Minimal sufficient executable acceptance and negative tests. Activate: Before implementation.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** Spec-Kit checklist, TDD. **Expected quality/context impact:** Avoid expanded test prose; preserve meaningful coverage. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `c2a77a1296b0d1d74907dbbd1efc8e2640f6eb1daa96e30478f4343d820a7c52`; codex SHA-256 `c73629e89e92996e7759290ce876783044c13b6489ed5fcd300185b65fcff1f6`; host folders differ. No invocation receipt inspected. Manifest note: Written for the trading repositories; its intent is covered by objective-delivery here.

### wp-one-shot-review
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Consolidated independent review. Activate: Risk-tier RUNTIME/PROTECTED and complex changes.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** differential-review, checker. **Expected quality/context impact:** One bounded independent pass; repair only material failures. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `298ca6e8f6e8370933ba0f753e637a719ba4e0b6216551ac7fe3541c976e191b`; codex SHA-256 `30bd851457b8fbe67b77d5b823ad46a2abec8f164098f68a91e51678cefe48b4`; host folders differ. No invocation receipt inspected. Manifest note: Written for the trading repositories; its intent is covered by objective-delivery here.

### wp-readiness-preflight
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Check dependencies, scope and environment. Activate: At objective start.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** objective-delivery, preflight script. **Expected quality/context impact:** Avoid wasted runs, fail early per lane. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `6837d4583a78ee45657353df27c849265e77ba1f4dc284fbdafe71ed6433aa8e`; codex SHA-256 `576ad0a36a3468e359f63bbf0032d7d5e3d38edfd97c48f44452bb0c5f3f55c8`; host folders differ. No invocation receipt inspected. Manifest note: Written for the trading repositories; its intent is covered by objective-delivery here.

### prompt-optimizer
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** https://github.com/getsentry/skills; revision d18b7aa8ba878354e5c348310230e652f7690f9c; license Apache-2.0.
- **Purpose/trigger:** Sharpen objective and eliminate redundant context. Activate: When dispatching nontrivial agent task.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** TokenEconomizer, ICM. **Expected quality/context impact:** Shorter relevant prompts; measure errors and input tokens. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `66eaddda651afc87581fa1f31ca910f7b97b2fd3ca6e3c4c3ea81d6db83d1748`; codex SHA-256 `74866f8cfae4f0934a415b1f5d987bbade6c7d3864d16210d71a33f904e5481f`; host folders differ. No invocation receipt inspected.

### pr-evidence-reconcile
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Reconcile exact head, CI and review receipts. Activate: Before merge/return.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** Checker, verify.py. **Expected quality/context impact:** Avoid stale reviews and reruns. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `2addbda98fc951b45e99e47862e49d612b79f55db967456b143370018ed418f4`; codex SHA-256 `e930e59b43cb47a65701dc1df13fadf5e51268782ab99244f561a05f8451b269`; host folders differ. No invocation receipt inspected. Manifest note: Written for the trading repositories; its intent is covered by objective-delivery here.

### verification-before-completion
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** https://github.com/obra/superpowers; revision bb92a77741419a4ab5f06e711a283343f1ada0c3; license MIT.
- **Purpose/trigger:** Demand fresh proof before success claims. Activate: Every nontrivial completion.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** verify.py, post-patch-validation. **Expected quality/context impact:** Saves false completions; test cost justified. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `08c83dfa8ebee9d741f991e670bfcfc6ea628c0fd53fc62faa836f2ba8e4c9a7`; codex SHA-256 `4ea732b07e7160525d694ec3a850add43ca05e2778f147ad98c8247640c1c413`; host folders differ. No invocation receipt inspected.

### session-handoff-compact
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Persist compact continuation. Activate: At milestone, pause, handoff.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** ICM, STATE.md. **Expected quality/context impact:** Avoid replaying transcripts. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `86adbb499b1ff93aad1c36ae1c861ad6aea4eac21eeba707949dda2f8a2c640a`; codex SHA-256 `3055120cdb7f8ec1045c7ac5ad606f1383c0f041dc8235b6fe45604ec21e6d4b`; host folders differ. No invocation receipt inspected. Manifest note: Written for the trading repositories; its intent is covered by objective-delivery here.

### doc-coauthoring
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/anthropics/skills; revision dbd4588f9e1033efb41dad4bef2f7947c8993d44; license per-skill (see upstream); doc-coauthoring has no LICENSE file in skill dir.
- **Purpose/trigger:** Collaborative structured writing and reader review. Activate: Material docs/specs or operator guide.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** Spec-Kit, objective-delivery. **Expected quality/context impact:** Avoid duplicated docs, improve clarity. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `ed4dde024da2be1540c546444b6a6de86efd4db6ebb3e0d7d8156640bfcea255`; codex SHA-256 `85fbad48d3c229db5f97b064829205ffb782768c2462c452755ebcbdeefc18c2`; host folders differ. No invocation receipt inspected.

### speckit-specify
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** https://github.com/github/spec-kit; revision 902ee5facce8791560e8e5a5eafbe9dee37cd2ea; license MIT.
- **Purpose/trigger:** Capture outcomes and constraints. Activate: New substantial objective or changed requirement.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** WP predraft. **Expected quality/context impact:** One canonical spec, no duplicated document. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `a43ca794edae102ad989b5f5dbd8053fe6eccbaf847c5a1b1176f3d5e02b76d7`; codex SHA-256 `3253feeb22371be4865df62749d89c961bc540602b35c83d6f1bd6c82b94627e`; host folders differ. No invocation receipt inspected.

### speckit-plan
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** https://github.com/github/spec-kit; revision 902ee5facce8791560e8e5a5eafbe9dee37cd2ea; license MIT.
- **Purpose/trigger:** Implementation architecture and sequencing. Activate: Nontrivial multi-component objective.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** WP preflight, ICM. **Expected quality/context impact:** Reduce implementation churn. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `1420214ca27e7ff980f088de22e00477280ee1a704a794012a1d256cb9c579ac`; codex SHA-256 `98936534e97f647c67dfb06b9874c6b5b6d6acca033f931d205b2f5e12a67254`; host folders differ. No invocation receipt inspected.

### speckit-tasks
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** https://github.com/github/spec-kit; revision 902ee5facce8791560e8e5a5eafbe9dee37cd2ea; license MIT.
- **Purpose/trigger:** Dependency-ordered tasks. Activate: Large objective or parallelizable lanes.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** Hermes decomposition. **Expected quality/context impact:** Reuse objective graph; no second scheduler. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `81176bd51a8b19bc9b07a3eaae55436426e6fe16060b3e11e51c4079a360e91e`; codex SHA-256 `0d124dc3108fbaa0d9106c447511f24c9f2d1c45ebf41a307e5a4e85f18fac5b`; host folders differ. No invocation receipt inspected.

### speckit-implement
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/github/spec-kit; revision 902ee5facce8791560e8e5a5eafbe9dee37cd2ea; license MIT.
- **Purpose/trigger:** Implement against accepted spec. Activate: Complex staged objective.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** objective-delivery. **Expected quality/context impact:** Do not run two competing implement workflows. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `745ac6a172619c17b003c7d35b4825b8977feb791b4599e3c91180abeb900ece`; codex SHA-256 `9cbcd24b2585b55b458ebb08bf73e51dffe8edd7e4cc2819fd56cf0bdcb5b350`; host folders differ. No invocation receipt inspected.

### speckit-analyze
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/github/spec-kit; revision 902ee5facce8791560e8e5a5eafbe9dee37cd2ea; license MIT.
- **Purpose/trigger:** Cross-check spec, plan, and tasks. Activate: Before complex implementation or drift.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** spec-to-code-compliance. **Expected quality/context impact:** Catch contradictions early. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `52b6b11703cd84cbb04cfa8c4e1df000b1466c1a3dfbecc8608173c3c120681e`; codex SHA-256 `152bbbf745946f585153aa88282091e1545adb96e46a1907eacc02e360d8898c`; host folders differ. No invocation receipt inspected.

### icm-architect
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** https://github.com/RinDig/icm-architect; revision 8bc2f5610d3843b3ffa31a142effe6b6337fef3c; license MIT.
- **Purpose/trigger:** Layered context and stable handoffs. Activate: Design/change knowledge map, or new project.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** ICM, handoff. **Expected quality/context impact:** Load relevant references only. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `b3f433972a70a25662fd9382efd768b7c9d59d99373b31a79d53e9f9882640e8`; codex SHA-256 `8da82d58c6a37bbc330d53ad719ef83cb06feeab6cbe159dfb56fcd27997de18`; host folders differ. No invocation receipt inspected.

### ponytail
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Simplify and minimize unnecessary implementation. Activate: Design and coding pass.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** code-simplifier. **Expected quality/context impact:** Remove overengineering without weakening invariants. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `bb17da9b04f6ebedf3176739d5d54d7f3d085d6d4f547a857e02161574613b33`; codex SHA-256 `bb17da9b04f6ebedf3176739d5d54d7f3d085d6d4f547a857e02161574613b33`; host folders match. No invocation receipt inspected.

### ponytail-review
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Review simplification and quality. Activate: Substantive implementation review.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** differential-review. **Expected quality/context impact:** Find needless code/debt during normal review. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `a475a06c5427ec1cb40a9dc1e54a894ce15f4238ba48799ae872f3bbd5d91239`; codex SHA-256 `a475a06c5427ec1cb40a9dc1e54a894ce15f4238ba48799ae872f3bbd5d91239`; host folders match. No invocation receipt inspected.

### ponytail-audit
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Audit complexity and unnecessary structure. Activate: Subsystem audit or repeated friction.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** code-simplifier, architectural review. **Expected quality/context impact:** Bound audit to high-value areas. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `d42624701c82bb128c4718f3117fa07bedad906883eda8a864b1b5d1141aa672`; codex SHA-256 `d42624701c82bb128c4718f3117fa07bedad906883eda8a864b1b5d1141aa672`; host folders match. No invocation receipt inspected.

### ponytail-debt
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Identify and prioritize technical debt. Activate: Recurring defects, debt cleanup.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** MIRROR. **Expected quality/context impact:** Focus on observed operational drag. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `5bd73308df6909a4458a880c5db663be9aedea83e9f559781830dedfd82a5769`; codex SHA-256 `5bd73308df6909a4458a880c5db663be9aedea83e9f559781830dedfd82a5769`; host folders match. No invocation receipt inspected.

### ponytail-gain
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Identify improvements and gains. Activate: Performance or throughput optimization.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** MIRROR, TokenEconomizer. **Expected quality/context impact:** Require before/after measurements. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `7d62d315ed1f6c50280c5002c5c45603ca7cf4e3cf7e7f23b26ec464b77fa0a2`; codex SHA-256 `7d62d315ed1f6c50280c5002c5c45603ca7cf4e3cf7e7f23b26ec464b77fa0a2`; host folders match. No invocation receipt inspected.

### ponytail-help
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Guide selection of Ponytail workflows. Activate: Unclear routing or skill onboarding.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** Registry router. **Expected quality/context impact:** Avoid invoking whole family. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `625790f1f8b8a01f81b6039d374dc3517c2a9db79a1dbdc6b4a9b9f3a7f86fd7`; codex SHA-256 `625790f1f8b8a01f81b6039d374dc3517c2a9db79a1dbdc6b4a9b9f3a7f86fd7`; host folders match. No invocation receipt inspected.

### code-simplifier
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/getsentry/skills; revision d18b7aa8ba878354e5c348310230e652f7690f9c; license Apache-2.0.
- **Purpose/trigger:** Simplify changed code while preserving behavior. Activate: Complex or sprawling diff.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** ponytail. **Expected quality/context impact:** Limit to affected scope; rerun tests. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `c7366a669d2d51d123b9e7fd60574cee7208d57e052ffe1c67aa374375d9f261`; codex SHA-256 `289fc2f3dd3e6ccefa04a6f0c71e20f4c22388cd9e37f17858566a1d227500ef`; host folders differ. No invocation receipt inspected.

### systematic-debugging
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/obra/superpowers; revision bb92a77741419a4ab5f06e711a283343f1ada0c3; license MIT.
- **Purpose/trigger:** Root-cause-first debugging. Activate: Unexpected test or runtime failure.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** find-bugs. **Expected quality/context impact:** Avoid repeated blind retries. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `1f44389fcf2024836da756ff897300261874515c56d2f62bd73da3b3ce8ecb5c`; codex SHA-256 `ba4938bd428378ec8d2de3f43f7487beaf24c52403428dc95e4e0b5c30431afc`; host folders differ. No invocation receipt inspected.

### property-based-testing
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/trailofbits/skills; revision 442fc9d6c89b1e937e6f7a477e7071ea75fcbea4; license CC-BY-SA-4.0 (attribution + share-alike; unmodified copy, attribution kept in PROVENANCE.json).
- **Purpose/trigger:** Generate invariant cases. Activate: Parser, idempotency, authorization, concurrency/data invariants.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** Hypothesis or existing test framework. **Expected quality/context impact:** More coverage; cost bounded by fixture/seed. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `3fd6360fd17823fe34179b153901623f9f455d69634526143db1aecd6a3e1a83`; codex SHA-256 `fdc824317c2c382d2a5bc97c575ec5c7d4eec68bca8ace2272bcae6b32baabf8`; host folders differ. No invocation receipt inspected.

### mutation-testing
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/trailofbits/skills; revision 442fc9d6c89b1e937e6f7a477e7071ea75fcbea4; license CC-BY-SA-4.0 (attribution + share-alike; unmodified copy, attribution kept in PROVENANCE.json).
- **Purpose/trigger:** Measure test sensitivity. Activate: High-risk core or weak coverage.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** property tests. **Expected quality/context impact:** Compute/time overhead; selective. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `96017caf19c3fbdc7506c02f17ccd8983668f113ecdd2e0ccb578ed5e3d718db`; codex SHA-256 `624ec65ad04db9734c0eec2a23cc6da731cad35821fa0a0f80b59efef49e6af4`; host folders differ. No invocation receipt inspected.

### differential-review
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/trailofbits/skills; revision 442fc9d6c89b1e937e6f7a477e7071ea75fcbea4; license CC-BY-SA-4.0 (attribution + share-alike; unmodified copy, attribution kept in PROVENANCE.json).
- **Purpose/trigger:** Risk-oriented diff analysis. Activate: Security-sensitive/changing contracts.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** WP one-shot review. **Expected quality/context impact:** Use exact diff rather than full repo. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `a26b8d889d8d1c3aa8d65ee1cac5f68862b238675f95b1cef2886c61ed6756da`; codex SHA-256 `e90ef34c09d87977141109fd9bb3e1a265e2cdeb0eef0ff4836efa2a38a0f172`; host folders differ. No invocation receipt inspected.

### post-patch-validation
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** https://github.com/trailofbits/skills; revision 442fc9d6c89b1e937e6f7a477e7071ea75fcbea4; license CC-BY-SA-4.0 (attribution + share-alike; unmodified copy, attribution kept in PROVENANCE.json).
- **Purpose/trigger:** Regression and negative tests after change. Activate: Each material patch.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** verification-before-completion. **Expected quality/context impact:** Fresh evidence; avoid repeated full suite where safe. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `697e4d436743534d33d85d2a0a992e6390b9874acebb887f9293c7f3aa29bf87`; codex SHA-256 `b74a7accce3d2ea54ccfea36490effde41f2e09c8c6b6a0ea4b3dfc292b7a9ed`; host folders differ. No invocation receipt inspected.

### canonical-evidence-audit
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Tie claims to immutable primary artifacts. Activate: Acceptance, data/research claims.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** pr-evidence-reconcile. **Expected quality/context impact:** Reduce false positives and duplicate searches. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `d71e2b0086501ce249687333b096862541bb18b725b9553e2f2fe4bd011a71b6`; codex SHA-256 `9282e0919b49b5eefc80cf3ad9afc69e8fa39a890986092896f994c4d9c394ad`; host folders differ. No invocation receipt inspected. Manifest note: Written for the trading repositories; its intent is covered by objective-delivery here.

### spec-to-code-compliance
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/trailofbits/skills; revision 442fc9d6c89b1e937e6f7a477e7071ea75fcbea4; license CC-BY-SA-4.0 (attribution + share-alike; unmodified copy, attribution kept in PROVENANCE.json).
- **Purpose/trigger:** Compare implementation against contract. Activate: New API, authority, requirements.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** speckit-analyze. **Expected quality/context impact:** Avoid feature drift. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `d1f9300b9b1ed04b8e8c656b9a5a2fb250b887e5b7b5508d10c751ba56919ade`; codex SHA-256 `e7217969ae2025286bbadab9e0eb414ed672c03b4fc39c7168b3390f47c1a021`; host folders differ. No invocation receipt inspected.

### runtime-authority-boundary-review
- **Policy/status:** M — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Check identity, permission and runtime boundaries. Activate: Authority, credential, isolation or CI changes.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** security-review, checker. **Expected quality/context impact:** Safety mandatory; never substitute prompt rules for isolation. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `5cc80324b217561577b1ba4cb2e1b44072eed8327b8a0bb8a457c03cc55ef50e`; codex SHA-256 `2783bea79956b38bfb2d0f7dd87239a08e8b4b9e117a2eaa5a193fd5f0fe0b78`; host folders differ. No invocation receipt inspected. Manifest note: Written for the trading repositories; its intent is covered by objective-delivery here.

### security-review
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** User-level installed originals; upstream unrecorded; recover local PROVENANCE/SKILL.md; revision unrecorded; license unrecorded.
- **Purpose/trigger:** Threat model and security check. Activate: Risky code and external access.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** Trail of Bits, Semgrep. **Expected quality/context impact:** Risk-tier depth limits cost. Actual token benefit unknown.
- **Evidence:** manifest scope user; codex SHA-256 `5918ebbfdd7164b8952738acf6c76efb8df1b32d32a04a2bb144663a1da2f611`; host folders match. No invocation receipt inspected.

### supply-chain-risk-auditor
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/trailofbits/skills; revision 442fc9d6c89b1e937e6f7a477e7071ea75fcbea4; license CC-BY-SA-4.0 (attribution + share-alike; unmodified copy, attribution kept in PROVENANCE.json).
- **Purpose/trigger:** Audit pins, dependencies, provenance and license. Activate: Dependency or skill additions/updates.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** OSV, lockfiles. **Expected quality/context impact:** Prevents unsafe installs; local checks first. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `0047967351521d076c6170a418a95715fdb2b889ebd073cdf7abb3dd9d86c3d2`; codex SHA-256 `13392bf2b5567caa0c6baab5d993cda471fab2b4c7926cb0fdb483bca1b5ffe9`; host folders differ. No invocation receipt inspected.

### secret-serialization
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/getsentry/skills; revision d18b7aa8ba878354e5c348310230e652f7690f9c; license Apache-2.0.
- **Purpose/trigger:** Detect secret leak paths. Activate: Logs, artifacts, auth, backups.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** security-review. **Expected quality/context impact:** Avoid costly incidents; redaction tests. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `7d8d17a7104eab7d924b925ae8c1d97d4586a5a771094c935057bfc26e1289a2`; codex SHA-256 `d718b0b12af26cd82ffe942a66a3f73b0da51bb16667b21d1aba32b1068337f4`; host folders differ. No invocation receipt inspected.

### gha-security-review
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/getsentry/skills; revision d18b7aa8ba878354e5c348310230e652f7690f9c; license Apache-2.0.
- **Purpose/trigger:** Check workflow privilege and untrusted inputs. Activate: GitHub Actions edits.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** CodeQL, security-review. **Expected quality/context impact:** Scope to changed CI. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `68dd4327fd221b91a65bee6b9737af7a75004b138b0e4ff69f673f6b80977c3a`; codex SHA-256 `d7cacb7388e12369d3249036f2ccd91163356c5a18ddd34b2146679b33d0ae59`; host folders differ. No invocation receipt inspected.

### semgrep
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/trailofbits/skills; revision 442fc9d6c89b1e937e6f7a477e7071ea75fcbea4; license CC-BY-SA-4.0 (attribution + share-alike; unmodified copy, attribution kept in PROVENANCE.json).
- **Purpose/trigger:** Static rule-based security analysis. Activate: High-risk diff or scheduled audit.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** Ruff, CodeQL; engine/rules required. **Expected quality/context impact:** Deterministic, tool runtime and terms checked. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `98c9bce12ca8b5264a7c2e72246e62e1fd640d4fea38296aeb477e6c57b7dba4`; codex SHA-256 `c0d781e8c6fd6066f15d5c4f6b437c8435670c11fb853701fa3586a2112b3328`; host folders differ. No invocation receipt inspected.

### codeql
- **Policy/status:** C — I: manifest installed, invocation unverified. **Source:** https://github.com/trailofbits/skills; revision 442fc9d6c89b1e937e6f7a477e7071ea75fcbea4; license CC-BY-SA-4.0 (attribution + share-alike; unmodified copy, attribution kept in PROVENANCE.json).
- **Purpose/trigger:** Semantic security queries. Activate: Security audit where private-repo entitlement exists.
- **Install/activate:** S — CC/CX reported files; Hm port test required. Existing user copies do not transfer into cloud Projects by default.
- **Dependencies/overlap:** Semgrep. **Expected quality/context impact:** Higher setup/runtime, targeted. Actual token benefit unknown.
- **Evidence:** manifest scope user; claude-code SHA-256 `24cb4d5dcedf75e8ab1bf1ad570adb06e8b076a5b21181c3367f2af2339c5099`; codex SHA-256 `673f8df27880a6dfca312dd8860a2f3332ee14813629d946a3682b0690bd643b`; host folders differ. No invocation receipt inspected.

### modern-python
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Idiomatic compatible Python. Activate: Python design or refactor.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** Ruff, code-simplifier. **Expected quality/context impact:** Less boilerplate; rules must match runtime. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### find-bugs
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Inspect defect patterns. Activate: Bug hunt or reviewer lane.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** systematic-debugging. **Expected quality/context impact:** Focused diff review. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### fp-check
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Validate possible false positives. Activate: Scanner finding triage.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** differential-review. **Expected quality/context impact:** Avoid spurious repairs. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### sharp-edges
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Find dangerous API misuse. Activate: Boundary design and config interfaces.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** security-review. **Expected quality/context impact:** Check safe defaults. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### variant-analysis
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Find related weaknesses. Activate: Confirmed bug pattern.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** Semgrep, ast-grep. **Expected quality/context impact:** Mechanical search first. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### hermes-alpha-reuse-check
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Find native or prior Hermes reuse. Activate: New Hermes capability.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** ADOPT LOOP. **Expected quality/context impact:** Avoid rebuilding native functionality; adapt trading-specific rules. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### cpw-migration-parity-review
- **Policy/status:** R — H: historical Codex inventory; current install unverified; routine usage excluded. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Legacy migration parity review. Activate: Only if actual CPW migration is in scope.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** spec-to-code-compliance. **Expected quality/context impact:** Not JARVIS default, avoid domain baggage. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### financial-invariant-check
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Financial-domain invariant checks. Activate: Future authorized financial project only.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** dimensional-analysis. **Expected quality/context impact:** Do not transfer trading authority. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### dimensional-analysis
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Units and dimensional consistency. Activate: Numeric calculations/data pipelines.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** financial-invariant-check. **Expected quality/context impact:** Prevent units errors. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### insecure-defaults
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Identify unsafe defaults. Activate: Auth/config/permissions.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** sharp-edges, security-review. **Expected quality/context impact:** Narrow security checks. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### sarif-parsing
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Parse and reconcile scanner output. Activate: SARIF results exist.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** Semgrep, CodeQL. **Expected quality/context impact:** Deterministic parsing before model. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### second-opinion
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Fresh independent external review. Activate: High risk or disagreement with verified account .
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** checker, Codex plugin. **Expected quality/context impact:** Separate quota; avoid redundant reviews. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### trailmark
- **Policy/status:** E — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Historical security candidate; exact definition unresolved. Activate: Recover original source, inspect purpose before test.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** security review. **Expected quality/context impact:** Unknown effect, no active use until verified. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### apple-design
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** High-quality minimalist UI design principles. Activate: Dashboard/UI stage only.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** frontend-design. **Expected quality/context impact:** Reference by need; avoid style duplication. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### awesome-design
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Design references and standards. Activate: UI exploration only.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** design-taste-frontend. **Expected quality/context impact:** Select one design workflow. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### design-taste-frontend
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Assess frontend design quality. Activate: UI implementation/review.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** impeccable, frontend-design. **Expected quality/context impact:** Targeted design critique. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### frontend-design
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Frontend visual and interaction design. Activate: User-facing interface.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** apple-design, impeccable. **Expected quality/context impact:** Use one lead design skill. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### high-end-visual-design
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Polished visual system. Activate: Dashboard/UI design.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** apple-design. **Expected quality/context impact:** Select by task not stack. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### image-to-code
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Implement authorized visual reference. Activate: Design handoff.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** frontend-design. **Expected quality/context impact:** Do not copy protected assets/UI. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### impeccable
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Refine visual and interaction polish. Activate: UI QA.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** design-taste-frontend. **Expected quality/context impact:** Target single polish pass. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### playwright-cli
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Browser-based end-to-end checks. Activate: Actual UI/browser workflow.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** Playwright tooling. **Expected quality/context impact:** Mechanical evidence/screenshots, avoid model browsing loops. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### redesign-existing-projects
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Improve existing UI. Activate: UI redesign.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** frontend-design. **Expected quality/context impact:** No need for a backend objective. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### ui-data-truth-check
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Ensure UI reflects real backend data. Activate: Dashboard/data integration.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** canonical-evidence-audit. **Expected quality/context impact:** Prevent misleading metrics. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### vercel-react-best-practices
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** React performance and code conventions. Activate: React/Next.js work.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** modern frontend standards. **Expected quality/context impact:** Only if chosen stack matches. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### web-design-guidelines
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Side20 historical skill inventory; canonical source unresolved, recover exact original.
- **Purpose/trigger:** Accessibility and UI quality review. Activate: Web UI changes.
- **Install/activate:** S — CX historical; CC/Hm portability unverified. 
- **Dependencies/overlap:** frontend-design. **Expected quality/context impact:** Checklist and browser evidence. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### imagegen
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Historical Codex host system catalog (check current host).
- **Purpose/trigger:** Generate original visual assets. Activate: Explicit asset or UI work.
- **Install/activate:** B — CX historical host; CC/Hm equivalent not assumed. 
- **Dependencies/overlap:** design tools. **Expected quality/context impact:** Provider feature; may consume quota. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### openai-docs
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Historical Codex host system catalog (check current host).
- **Purpose/trigger:** Verify current OpenAI official docs. Activate: OpenAI auth/config/API behavior.
- **Install/activate:** B — CX historical host; CC/Hm equivalent not assumed. 
- **Dependencies/overlap:** official docs. **Expected quality/context impact:** Look up only required sections. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### review-agent
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Historical Codex host system catalog (check current host).
- **Purpose/trigger:** Fresh review role. Activate: Risk-tier independent review.
- **Install/activate:** B — CX historical host; CC/Hm equivalent not assumed. 
- **Dependencies/overlap:** WP one-shot review. **Expected quality/context impact:** Avoid duplicate reviewers. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### skill-creator
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Historical Codex host system catalog (check current host).
- **Purpose/trigger:** Create or adapt agent skills. Activate: Gap requires a reusable skill.
- **Install/activate:** B — CX historical host; CC/Hm equivalent not assumed. 
- **Dependencies/overlap:** SkillOPT. **Expected quality/context impact:** Test version and invocation. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

### skill-installer
- **Policy/status:** C — H: historical Codex inventory; current install unverified. **Source:** Historical Codex host system catalog (check current host).
- **Purpose/trigger:** Install from supported source. Activate: Approved candidate with exact provenance.
- **Install/activate:** B — CX historical host; CC/Hm equivalent not assumed. 
- **Dependencies/overlap:** ADOPT admission. **Expected quality/context impact:** Never assumes install = benefit. Actual token benefit unknown.
- **Evidence:** Historical inventory only; verify definition, installation and real invocation.

## 4. Additional research candidates, methods and enabling technologies
These records are separate types in the same capability namespace, not a second orchestration system. No new installations or executions were performed in this analysis. A status of approved means policy approval to evaluate/use inside existing scope after admission. Versions only asserted where supplied manifest records them. All unpinned inputs must be resolved before installation.

### ADOPT LOOP 2.1-R
- **Type/policy/status:** method; M; Retained; repo method; use receipts to verify. **Source:** Official JARVIS Wave 4 docs/ADOPT_LOOP_2_1_R.md.
- **Purpose/activation:** Adopt scoped tools with reproducible evidence. Trigger: Capability gap or release drift.
- **Install/activate:** M (versioned process and acceptance evidence); CC/Codex/Hermes.
- **Dependencies/overlap:** Existing registry/gateway; no independent scheduler. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Existing registry/gateway; no independent scheduler baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### MIRROR
- **Type/policy/status:** method; M; Approved; outcome not verified. **Source:** Side10 master plan §6; Wave4 transfer register.
- **Purpose/activation:** Measure, Inspect, Reconcile, Revise, Optimize, Record. Trigger: Every major objective; recurring defect twice.
- **Install/activate:** M (versioned process and acceptance evidence); CC/Codex/Hermes.
- **Dependencies/overlap:** Compound retrospect, handoff. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Compound retrospect baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### ICM
- **Type/policy/status:** method; M; Approved pattern, not extra service. **Source:** https://github.com/RinDig/Interpretable-Context-Methodology.
- **Purpose/activation:** Filesystem context stages and canonical decisions. Trigger: Objective start/handoff and knowledge organization.
- **Install/activate:** M (versioned process and acceptance evidence); CC/Codex/Hermes.
- **Dependencies/overlap:** icm-architect, STATE.md. **Expected impact:** Task-specific quality/reuse benefit; measure against existing icm-architect baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### EdgePath
- **Type/policy/status:** method; E; Discovered, no compliance claim. **Source:** Side25 archive referenced in R9; original definition unrecovered.
- **Purpose/activation:** Unknown exact implementation. Trigger: Recover source before evaluating.
- **Install/activate:** M (versioned process and acceptance evidence); Unverified.
- **Dependencies/overlap:** Possible WP/ICM overlap. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Possible WP/ICM overlap baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Agent Skills standard
- **Type/policy/status:** format; M; Approved standard; actual host portability needs test. **Source:** https://agentskills.io/home.
- **Purpose/activation:** Portable metadata, instructions, resources. Trigger: Every skill import.
- **Install/activate:** M (versioned process and acceptance evidence); CC/Codex/Hermes conditional.
- **Dependencies/overlap:** Host-specific adapters. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Host-specific adapters baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### EGM
- **Type/policy/status:** method; C; Approved adapted pattern. **Source:** https://github.com/google/elephant-goldfish-model.
- **Purpose/activation:** Fresh-context specification critique. Trigger: Coupled/high-risk design or drift.
- **Install/activate:** M (versioned process and acceptance evidence); CC/Codex/Hermes.
- **Dependencies/overlap:** Independent checker, wp-one-shot-review. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Independent checker baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Microsoft SkillOpt
- **Type/policy/status:** optimizer; E; Deferred by 001; approved evaluation only. **Source:** https://github.com/microsoft/SkillOpt; recorded revision f1c96ee5e3ebbd375693e1b2b2ca7bce47c4a086; license MIT.
- **Purpose/activation:** Bounded learned skill edits with held-out validation. Trigger: Prepare isolated pilot now; evaluate after >=12 accepted objectives or sufficient matched fixtures.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC/Codex via adapter; Hermes candidate.
- **Dependencies/overlap:** Skill-creator, DSPy GEPA; model/backend, holdouts. **Expected impact:** Potential context/usage improvement, may add optimizer/model overhead; compare accepted outcomes. **Evidence:** 001 manifest deferred; Needs a frozen holdout of accepted JARVIS objectives; revisit after 12.

### Microsoft TokenEconomizer
- **Type/policy/status:** plugin; E; Deferred by 001; approved evaluation only. **Source:** https://github.com/microsoft/TokenEconomizer; recorded revision 7cdeb264383e9600445b1d86a6d5a4304a540ead; license MIT.
- **Purpose/activation:** Session-informed tool pruning, micro-skills and repeat-loop guard. Trigger: Prepare pilot now; compare after >=10 real worker sessions, sooner synthetic loopguard test.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC/Codex; Hermes experimental.
- **Dependencies/overlap:** ICM, native context controls; session traces/hooks. **Expected impact:** Potential context/usage improvement, may add optimizer/model overhead; compare accepted outcomes. **Evidence:** 001 manifest deferred; Learns from repeated sessions in one repository; revisit after 10 real worker sessions. The runner already limits tools and passes accepted lessons to the planner.

### Addy Osmani agent-skills
- **Type/policy/status:** skill pack; C; Discovered/deferred; selective evaluation. **Source:** https://github.com/addyosmani/agent-skills; recorded revision abeb209c43eb9fff62ab078d48c16d8d11d6257c; license MIT.
- **Purpose/activation:** Selective requirements, constraints, planning and verification skills. Trigger: Measured gap in existing workflow.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC/Codex; Hermes port test.
- **Dependencies/overlap:** Spec-Kit, WP, Superpowers. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Spec-Kit baseline. **Evidence:** 001 manifest deferred; Overlaps installed testing and review skills; adopt one at a time on a measured gap.

### spec-driven-development (Addy candidate)
- **Type/policy/status:** skill; C; Discovered; verify exact skill path. **Source:** https://github.com/addyosmani/agent-skills.
- **Purpose/activation:** Spec-first delivery. Trigger: Complex specs where Spec-Kit insufficient.
- **Install/activate:** S; inspect exact skill definition; CC/Codex; Hermes candidate.
- **Dependencies/overlap:** Spec-Kit, WP. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Spec-Kit baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### constraint-driven-development (Addy candidate)
- **Type/policy/status:** skill; C; Discovered; verify exact skill path. **Source:** https://github.com/addyosmani/agent-skills.
- **Purpose/activation:** Preserve explicit constraints. Trigger: High-risk scope/architecture.
- **Install/activate:** S; inspect exact skill definition; CC/Codex; Hermes candidate.
- **Dependencies/overlap:** AGENTS, WP predraft. **Expected impact:** Task-specific quality/reuse benefit; measure against existing AGENTS baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### planning-and-task-breakdown (Addy candidate)
- **Type/policy/status:** skill; C; Discovered; verify exact skill path. **Source:** https://github.com/addyosmani/agent-skills.
- **Purpose/activation:** Dependency decomposition. Trigger: Large independent lanes.
- **Install/activate:** S; inspect exact skill definition; CC/Codex; Hermes candidate.
- **Dependencies/overlap:** Hermes, Spec-Kit tasks. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Hermes baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Compound Engineering
- **Type/policy/status:** plugin; C; Deferred wholesale; adapt selected parts. **Source:** https://github.com/EveryInc/compound-engineering-plugin; recorded revision 0352f7cf2ca479365503629f964d7b67432e6375; license MIT.
- **Purpose/activation:** Reusable solutions, review and retro patterns. Trigger: Gap in evidence or reuse.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC; Codex/Hermes port test.
- **Dependencies/overlap:** MIRROR, ICM, WP. **Expected impact:** Task-specific quality/reuse benefit; measure against existing MIRROR baseline. **Evidence:** 001 manifest deferred; Its reusable-lesson pattern is implemented as gateway knowledge records; the plugin would add a second workflow.

### ce-compound
- **Type/policy/status:** skill; C; Discovered; recover exact version. **Source:** https://github.com/EveryInc/compound-engineering-plugin.
- **Purpose/activation:** Capture reusable fixes. Trigger: Recurring fix reuse.
- **Install/activate:** S; inspect exact skill definition; CC; other hosts test.
- **Dependencies/overlap:** MIRROR/ICM. **Expected impact:** Task-specific quality/reuse benefit; measure against existing MIRROR/ICM baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### ce-retro
- **Type/policy/status:** skill; C; Discovered; avoid duplication. **Source:** https://github.com/EveryInc/compound-engineering-plugin.
- **Purpose/activation:** Retrospective. Trigger: MIRROR shortfall.
- **Install/activate:** S; inspect exact skill definition; CC; other hosts test.
- **Dependencies/overlap:** MIRROR. **Expected impact:** Task-specific quality/reuse benefit; measure against existing MIRROR baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### ce-review
- **Type/policy/status:** skill; C; Discovered, compare. **Source:** https://github.com/EveryInc/compound-engineering-plugin.
- **Purpose/activation:** Evidence-aware review. Trigger: Independent review quality gap.
- **Install/activate:** S; inspect exact skill definition; CC; other hosts test.
- **Dependencies/overlap:** WP one-shot, checker. **Expected impact:** Task-specific quality/reuse benefit; measure against existing WP one-shot baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### ce-bakeoff
- **Type/policy/status:** skill; E; Discovered. **Source:** https://github.com/EveryInc/compound-engineering-plugin.
- **Purpose/activation:** Compare alternatives. Trigger: Decision materially uncertain.
- **Install/activate:** S; inspect exact skill definition; CC; other hosts test.
- **Dependencies/overlap:** ADOPT experiments. **Expected impact:** Task-specific quality/reuse benefit; measure against existing ADOPT experiments baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Superpowers
- **Type/policy/status:** plugin; C; Host-supplied per 001 script; full pack not pinned by JARVIS. **Source:** https://github.com/obra/superpowers; recorded revision 522986dabe61efd8bee711a6ffe30df679cf6195; license MIT.
- **Purpose/activation:** Selected TDD/debug/review skills. Trigger: Targeted gap, no duplicate full process.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC/Codex; Hermes portability test.
- **Dependencies/overlap:** Spec-Kit/WP; native subagents. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Spec-Kit/WP; native subagents baseline. **Evidence:** 001 manifest deferred; Supplied to Claude Code sessions by the host app, not installed or pinned by JARVIS.

### brainstorming (Superpowers)
- **Type/policy/status:** skill; C; Discovered; exact definition/activation verify. **Source:** https://github.com/obra/superpowers.
- **Purpose/activation:** Clarify requirements and alternatives. Trigger: Ambiguous design.
- **Install/activate:** S; inspect exact skill definition; CC/Codex; Hermes candidate.
- **Dependencies/overlap:** WP predraft, Spec-Kit. **Expected impact:** Task-specific quality/reuse benefit; measure against existing WP predraft baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### test-driven-development (Superpowers)
- **Type/policy/status:** skill; C; Discovered; avoid brittle test ceremony. **Source:** https://github.com/obra/superpowers.
- **Purpose/activation:** Acceptance-first red/green testing. Trigger: New behavior with executable tests.
- **Install/activate:** S; inspect exact skill definition; CC/Codex; Hermes candidate.
- **Dependencies/overlap:** WP minimum test. **Expected impact:** Task-specific quality/reuse benefit; measure against existing WP minimum test baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Trail of Bits skills
- **Type/policy/status:** skill pack; C; Subset installed, full pack not approved automatic installation. **Source:** https://github.com/trailofbits/skills.
- **Purpose/activation:** Specialist security/analysis library. Trigger: Threat-model or scanner gap.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC/Codex; Hermes portability test.
- **Dependencies/overlap:** Installed subset; licenses and dependencies per skill. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Installed subset; licenses and dependencies per skill baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Sentry skills
- **Type/policy/status:** skill pack; C; Subset installed. **Source:** https://github.com/getsentry/skills.
- **Purpose/activation:** Engineering quality and security skills. Trigger: Specific uncovered need.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC/Codex; Hermes portability test.
- **Dependencies/overlap:** Installed subset, other security tools. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Installed subset baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Anthropic skills
- **Type/policy/status:** skill pack; C; Subset installed. **Source:** https://github.com/anthropics/skills.
- **Purpose/activation:** Document and workflow capabilities. Trigger: Relevant artifact task.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC; Codex/Hermes test.
- **Dependencies/overlap:** doc-coauthoring and existing docs tooling. **Expected impact:** Task-specific quality/reuse benefit; measure against existing doc-coauthoring and existing docs tooling baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Codex plugin for Claude Code
- **Type/policy/status:** plugin; C; W3 benchmark; not verified installed. **Source:** https://github.com/openai/codex-plugin-cc.
- **Purpose/activation:** Independent review, optional rescue. Trigger: High-risk read-only review or approved repair.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC+Codex.
- **Dependencies/overlap:** Direct official Codex CLI baseline; Node/auth. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Direct official Codex CLI baseline; Node/auth baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Native CC/Codex subagents
- **Type/policy/status:** host mechanism; M; Approved; test applicable host. **Source:** https://code.claude.com/docs/en/sub-agents ; https://learn.chatgpt.com/docs/agent-configuration/subagents.
- **Purpose/activation:** Scoped delegation and bounded specialist context. Trigger: Disjoint work, independent check or narrow search.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC/Codex; Hermes dispatches worker.
- **Dependencies/overlap:** No second orchestrator. **Expected impact:** Task-specific quality/reuse benefit; measure against existing No second orchestrator baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Claude Agent Teams
- **Type/policy/status:** host mechanism; E; Experimental; not default unattended worker path. **Source:** https://code.claude.com/docs/en/agent-teams.
- **Purpose/activation:** Interactive peer collaboration. Trigger: Only if independently beneficial and supported.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC.
- **Dependencies/overlap:** Native subagents, Projects; higher token cost. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Native subagents baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Hermes grounded-citations
- **Type/policy/status:** skill; C; Wave2 native probe at separate HEAD; runtime pin compatibility pending. **Source:** https://github.com/NousResearch/hermes-agent (skills/research/grounded-citations).
- **Purpose/activation:** Source-grounded claims, ledger. Trigger: Research or evidence task.
- **Install/activate:** S; inspect exact skill definition; Hermes; other host port test.
- **Dependencies/overlap:** canonical-evidence-audit. **Expected impact:** Task-specific quality/reuse benefit; measure against existing canonical-evidence-audit baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Hermes oss-forensics
- **Type/policy/status:** skill; C; Wave2 source/native component tests; actual runtime activation unverified. **Source:** https://github.com/NousResearch/hermes-agent (optional-skills/security/oss-forensics).
- **Purpose/activation:** Evidence store for source audit. Trigger: OSS adoption or supply-chain review.
- **Install/activate:** S; inspect exact skill definition; Hermes; other host port test.
- **Dependencies/overlap:** supply-chain-risk-auditor. **Expected impact:** Task-specific quality/reuse benefit; measure against existing supply-chain-risk-auditor baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Honcho memory
- **Type/policy/status:** skill/service; E; Discovered; no production integration. **Source:** https://github.com/plastic-labs/honcho.
- **Purpose/activation:** Conversation memory comparator. Trigger: Synthetic isolated retrieval/deletion benchmark.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; Hermes/CC/Codex candidate.
- **Dependencies/overlap:** ICM, Hermes native memory. **Expected impact:** Task-specific quality/reuse benefit; measure against existing ICM baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### DSPy GEPA
- **Type/policy/status:** optimizer; E; Discovered; defer until need. **Source:** https://github.com/stanfordnlp/dspy.
- **Purpose/activation:** Feedback-based prompt optimizer. Trigger: Structured tasks where SkillOpt fails.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; External tool.
- **Dependencies/overlap:** SkillOpt; backend and holdout. **Expected impact:** Potential context/usage improvement, may add optimizer/model overhead; compare accepted outcomes. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Serena
- **Type/policy/status:** MCP/tool; E; W3 benchmark; no installation verified. **Source:** https://github.com/oraios/serena.
- **Purpose/activation:** Symbol and semantic code navigation. Trigger: Large-repo search cost measured.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC/Codex/MCP or Hermes adapter.
- **Dependencies/overlap:** rg, LSP, ast-grep. **Expected impact:** Task-specific quality/reuse benefit; measure against existing rg baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### codebase-memory-mcp
- **Type/policy/status:** MCP/tool; E; W3 benchmark; no installation verified. **Source:** https://github.com/octacity-org/codebase-memory-mcp.
- **Purpose/activation:** Local code graph retrieval. Trigger: Measured repeated repo navigation cost.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC/Codex/Hermes adapter.
- **Dependencies/overlap:** Serena, ICM; stale index test. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Serena baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### ast-grep
- **Type/policy/status:** tool; C; W3 optional; use only verified install. **Source:** https://github.com/ast-grep/ast-grep.
- **Purpose/activation:** Mechanical structural code search. Trigger: Pattern search/codemod.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; All via CLI.
- **Dependencies/overlap:** rg, AST, Serena. **Expected impact:** Task-specific quality/reuse benefit; measure against existing rg baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Reviewdog
- **Type/policy/status:** tool; C; W3 candidate. **Source:** https://github.com/reviewdog/reviewdog.
- **Purpose/activation:** CI annotation of deterministic findings. Trigger: CI review annotations needed.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; All via CI.
- **Dependencies/overlap:** SARIF parser, PR evidence. **Expected impact:** Task-specific quality/reuse benefit; measure against existing SARIF parser baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Ruff
- **Type/policy/status:** tool; C; Active in 001 manifest; reported benchmark, exact-head recheck. **Source:** https://github.com/astral-sh/ruff; recorded revision 0.17.8; license MIT.
- **Purpose/activation:** Deterministic Python lint. Trigger: Python changed files.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; JARVIS sandbox; CC/Codex through adapter.
- **Dependencies/overlap:** Pyflakes, syntax checks, modern-python. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Pyflakes baseline. **Evidence:** 001 manifest reports active, fixture 8/8 vs 5/8 and 1/8; exact lock wheel SHA-256 c7bd5ecaa7d7546b337e0219be60a935b1bb9ef390fa337c7879b691bc022824; actual historical consumer, check final exact head.

### Herdr orchestration skill
- **Type/policy/status:** skill; E; W3 monitor; source/license unresolved. **Source:** https://github.com/kyl-er/herdr-orchestration-skill.
- **Purpose/activation:** Operator terminal navigation/coordination. Trigger: PTY adapter pilot only.
- **Install/activate:** S; inspect exact skill definition; CC/Hermes possible.
- **Dependencies/overlap:** Direct CLI, Hermes dispatch. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Direct CLI baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Herdr Core
- **Type/policy/status:** tool; E; W3 benchmark; no second task authority. **Source:** https://github.com/herdrdev/herdr-core.
- **Purpose/activation:** Optional headless terminal manager. Trigger: If official CLI loses needed interaction.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; External adapter.
- **Dependencies/overlap:** Direct CLI, tmux; socket scope. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Direct CLI baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Godmode Ecomode patterns
- **Type/policy/status:** method; C; Adapt pattern only; whole config rejected. **Source:** https://github.com/neuron-one/GODMODE.
- **Purpose/activation:** Selective role routing. Trigger: Measure cheaper narrow tasks vs baseline.
- **Install/activate:** M (versioned process and acceptance evidence); CC/Codex/Hermes adapted.
- **Dependencies/overlap:** Native subagents, Hermes policy. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Native subagents baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Claude Delegator
- **Type/policy/status:** plugin; R; Rejected archived dependency per W3. **Source:** https://github.com/jarrodwatts/claude-delegator.
- **Purpose/activation:** Legacy cross-agent bridge. Trigger: None; official plugin/CLI supersedes.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC.
- **Dependencies/overlap:** Codex removed legacy MCP path. **Expected impact:** Avoid redundant context, runtime or policy risk; no activation. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Westy8 Godmode wholesale
- **Type/policy/status:** plugin; R; Rejected install per W3. **Source:** https://github.com/Westy8/godmode.
- **Purpose/activation:** Duplicative workflow. Trigger: None; isolated concept only.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC.
- **Dependencies/overlap:** Native CC settings, existing controls. **Expected impact:** Avoid redundant context, runtime or policy risk; no activation. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### usegodmode commercial
- **Type/policy/status:** tool; R; Rejected purchase; no verified need. **Source:** https://usegodmode.com/legal/terms.
- **Purpose/activation:** Commercial coworker. Trigger: None for baseline.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; External.
- **Dependencies/overlap:** Native CLI and Hermes. **Expected impact:** Avoid redundant context, runtime or policy risk; no activation. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Compound wholesale workflow
- **Type/policy/status:** plugin; R; Superseded by integrated workflow; select specific skill only. **Source:** https://github.com/EveryInc/compound-engineering-plugin.
- **Purpose/activation:** Duplicate full lifecycle. Trigger: Do not install as parallel authority.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC.
- **Dependencies/overlap:** ADOPT/MIRROR/ICM. **Expected impact:** Avoid redundant context, runtime or policy risk; no activation. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### rtk-ai/icm
- **Type/policy/status:** tool; E; Monitor. **Source:** https://github.com/rtk-ai/icm.
- **Purpose/activation:** Different memory product; not Jake's ICM. Trigger: Only if retrieval gap.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; External.
- **Dependencies/overlap:** Native memory/ICM; local index/model. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Native memory/ICM; local index/model baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Strix
- **Type/policy/status:** tool; E; W4 benchmark; verify false positives and cost. **Source:** https://github.com/usestrix/strix.
- **Purpose/activation:** Security testing in owned sandbox. Trigger: Clearly scoped owned/test target.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; External adapter.
- **Dependencies/overlap:** Semgrep, deterministic scanning. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Semgrep baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Claude Code Setup
- **Type/policy/status:** config pack; C; Adapt project patterns, no global rewrite. **Source:** https://github.com/rse/claude-code-setup.
- **Purpose/activation:** Configuration patterns. Trigger: Specific hook/automation gap.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC.
- **Dependencies/overlap:** Native settings. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Native settings baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Agent Reach
- **Type/policy/status:** tool/skill router; E; W4 pilot; no blanket connector install. **Source:** https://github.com/Panniantong/Agent-Reach.
- **Purpose/activation:** Authorized connector selection. Trigger: Research source gap.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; Hermes/CC adapter.
- **Dependencies/overlap:** Official APIs, MCP, existing connectors. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Official APIs baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Reverse API Engineer
- **Type/policy/status:** tool/skill; E; W4 pilot, no auth bypass. **Source:** https://github.com/kalil0321/reverse-api-engineer.
- **Purpose/activation:** Typed client generation from owned/authorized traffic. Trigger: Owned endpoint lab only.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; CC/Codex/Hermes adapter.
- **Dependencies/overlap:** OpenAPI, Playwright, official API. **Expected impact:** Task-specific quality/reuse benefit; measure against existing OpenAPI baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### PaperOrchestra
- **Type/policy/status:** method; C; Adapt evidence pattern; not manuscript pipeline. **Source:** https://github.com/google-research/paper-orchestra.
- **Purpose/activation:** Structured research and critique. Trigger: Complex evidence synthesis.
- **Install/activate:** M (versioned process and acceptance evidence); CC/Codex/Hermes adapted.
- **Dependencies/overlap:** Grounded citations, EGM. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Grounded citations baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### FreeLLMAPI
- **Type/policy/status:** tool; E; W4 synthetic experimental only. **Source:** https://github.com/tashfeenahmed/freellmapi.
- **Purpose/activation:** Measure permitted free provider availability. Trigger: Synthetic low-risk classification only.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; Hermes adapter candidate.
- **Dependencies/overlap:** Direct provider routing. **Expected impact:** Task-specific quality/reuse benefit; measure against existing Direct provider routing baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Prism
- **Type/policy/status:** tool; E; W4 benchmark, headless fit unknown. **Source:** https://github.com/FortoGraphy/prism-download-manager.
- **Purpose/activation:** Authorized transfer/resume. Trigger: Specific public download need.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; External.
- **Dependencies/overlap:** curl/wget/aria2. **Expected impact:** Task-specific quality/reuse benefit; measure against existing curl/wget/aria2 baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### PersonaPlex
- **Type/policy/status:** model/tool; E; W4 defer; no CPU VPS baseline. **Source:** https://github.com/NVIDIA/personaplex.
- **Purpose/activation:** Voice interaction. Trigger: Future voice stage with suitable compute.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; Hermes adapter candidate.
- **Dependencies/overlap:** ASR/TTS. **Expected impact:** Task-specific quality/reuse benefit; measure against existing ASR/TTS baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### Obsidian
- **Type/policy/status:** tool; C; W4 optional, not runtime. **Source:** https://obsidian.md/license.
- **Purpose/activation:** Human Markdown view. Trigger: Optional operator knowledge browsing.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; Human.
- **Dependencies/overlap:** ICM files, no second truth. **Expected impact:** Task-specific quality/reuse benefit; measure against existing ICM files baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

### SkillLens / Resource2Skill / EnvOpt / EvalOpt / Freehand
- **Type/policy/status:** optimizer family; E; Newly surfaced upstream family; exact projects/pins and individual suitability unresolved. **Source:** https://github.com/microsoft/SkillOpt.
- **Purpose/activation:** Adjacent AgentOpt candidates for evaluation design and resource conversion. Trigger: After SkillOpt baseline demonstrates a gap.
- **Install/activate:** T; exact pin, isolated install/host integration, actual consumer and rollback; External; compatibility unverified.
- **Dependencies/overlap:** SkillOpt, ADOPT, existing evidence. **Expected impact:** Task-specific quality/reuse benefit; measure against existing SkillOpt baseline. **Evidence:** Prior discovery/method evidence or proposed classification; no JARVIS utilization shown.

## 5. One capability system, no duplicate registry
Use existing `config/engineering_capabilities.json` (generated host inventory), `config/capabilities.lock.json` (runtime activation lock), and broader candidate registry. Extend existing schema and generator `scripts/skills_manifest.py` rather than create an independent database. This Markdown file is the maintainable human view; generate inventory portions from the same canonical records, and keep policy fields in versioned existing candidate metadata. Let host installation observations vary by environment. A candidate ID must be stable across CC/CX/Hm adapters; source URL + immutable revision + artifact digest deduplicates. Retain observed host-specific hashes instead of forcing parity. A skill and external executable can have related IDs and explicit dependencies; don't confer executable authority through skill activation.

Recommended schema additions (reuse current field names where possible):
- `canonical_id, kind, name, source, revision, license, artifact_digest, host_observations[{runtime,version,scope,path,hash,discovered_at,installed}], policy, triggers, purpose, overlaps, dependencies, data_scope, egress, credential_class, cost_cap, state, approval, last_used_at, proof_level, evidence_refs, measured_benefit, rollback, next_review`.
- Invocation receipt per objective and host: objective/job ID, exact repo head, canonical skill ID and digest, step, reason/routing source (explicit/automatic), actual invoked event or explicit tool/skill load, output/evidence reference, expected change, acceptance outcome, usage if exposed, alternate/skipped reason. A mention of the skill in a generated final is only a claim. Record host event or reproducible trace where available; never log raw secrets or unrestricted transcripts.
- For CC local/remote, use supported lifecycle/skill event APIs where available; verify whether the host exposes actual skill load before designing event-specific automation. If not, explicitly invoke relevant skills and collect auditable evidence of invocation plus actual check/output. Codex: record native structured events and explicit skill selection where supported. Hermes: resolve approved skill metadata with admission, invoke only scoped content and record consumer/tool events. No pretend standardized event exists across all hosts.
- Generate human report on demand; version policy/approved metadata; runtime observations and raw logs in scoped evidence store. CI validates schema, duplicate canonical IDs, known states, required provenance, digest drift, no unauthorized activation, and missing receipts for applicable obligations. A missing receipt means unknown, not failure of underlying software. During early adoption surface as explicit gap; hard-gate objectively required acceptance checks and proven access boundaries.
- Avoid making registry a prompt dump: root instructions reference a short router, then query candidate by tags/purpose. Mandatory does not mean all definitions loaded every turn. No eager whole-pack activation; no extra model calls for deterministic checks. Failed experiments remain visible.

## 6. Adoption and measurement plan (next objective)
1. After JARVIS-001 final review and accepted head, reconcile final manifest/ledger. Collect actual local CC/CX discovered skill paths and host version; identify user/project shadowing. Capture exact originals for WP/Ponytail and normalize host-specific differences only after license/rights and checksum verification. Do not edit live global copies. Materialize approved subset inside repo; verify both hosts from clean sessions; Hermes on dedicated test worker.
2. Review all M entries and explicit stage mapping. Implement one skill-routing wrapper plus receipts with minimal overhead. Test a normal small objective, a runtime-boundary change and an independent review, ensuring only appropriate conditional skills activate.
3. Prepare TokenEconomizer and SkillOpt now in isolated evaluation lanes; do not defer setup purely for a fixed count. Start deterministic synthetic loop/tool-prune and optimization pipeline tests immediately. For paid/model-heavy experiments, use authorized quotas and scrubbed JARVIS-only data. CC's current provisional 10 real-session/12 accepted-objective thresholds are starting sample criteria, not proof of statistical sufficiency; establish paired frozen fixtures first. Do not fabricate results.
4. TokenEconomizer: establish TE-off baseline; evaluate tool-prune and loop guard separately; leave micro-skill proposer off initially until worth its calls; inspect history-import scope, avoid global transcript collection; do not prune required safety/verification tools. Record net usage including proposal/reflection cost, quality, latency, cache effects; enable only per project after matched test. Rollback disable plugin or individual mechanisms and restore previous configuration.
5. SkillOpt: use a frozen baseline skill, non-overlapping training/validation/blind test, deterministic acceptance and independent review. Never optimize authority, permissions, test oracle, or cost caps automatically. Save candidate and retained baseline; canary low-risk tasks. Include optimizer calls and deployment overhead in benefit.
6. Comparison method: same exact base/model/effort/budget/acceptance, randomized paired runs; measure accepted objectives per usage-window, input/output/cached tokens if exposed, quota delta (not dollars), rework, defects, intervention count, wall time; separate paid cost as observable. Promote when acceptance and safety are noninferior plus meaningful improvement (provisional target ≥20% net usage OR fewer owner touches without quality loss). Do not use skill count as KPI. If insufficient evidence, retain baseline and label uncertainty.
7. Weekly aggregate: registry additions/replacements/revocations, proof levels, activation coverage on applicable stages, measured quality/usage, needless loads, failures, duplicate candidates and upcoming source changes. Only review changed/relevant tools. MIRROR at each major objective.

## 7. Primary references and provenance
- Project sources: R1–R4 ADOPT LOOP 2.0 (esp. R2/R3); R9 strategic discovery package and consolidated register; B01–B20 evaluation; Wave2 native knowledge/evidence; Wave3 engineering candidates and capability map; Wave4 transfer/usage, architecture, ADOPT 2.1-R and evidence. Side20 55-skill inventory archived in Wave4.
- Current snapshot: [PR #1](https://github.com/toobigtofailbot-maker/jarvis/pull/1), [manifest generator](https://github.com/toobigtofailbot-maker/jarvis/blob/0abcece7aaef4683c33924748b315b6bd3f3197a/scripts/skills_manifest.py), [manifest](https://github.com/toobigtofailbot-maker/jarvis/blob/0abcece7aaef4683c33924748b315b6bd3f3197a/config/engineering_capabilities.json), [capability lock](https://github.com/toobigtofailbot-maker/jarvis/blob/0abcece7aaef4683c33924748b315b6bd3f3197a/config/capabilities.lock.json), [AGENTS](https://github.com/toobigtofailbot-maker/jarvis/blob/0abcece7aaef4683c33924748b315b6bd3f3197a/AGENTS.md). Read-only observation; no file/repo edits.
- Official documentation checked 2026-12-30: https://code.claude.com/docs/en/claude-projects ; https://code.claude.com/docs/en/features-overview ; https://learn.chatgpt.com/docs/build-skills ; https://learn.chatgpt.com/docs/customization/overview ; https://github.com/microsoft/TokenEconomizer ; https://github.com/microsoft/SkillOpt .
- Unknown original upstream URLs are intentionally marked unknown; missing original skill files and actual final invocation receipts are not reconstructed or fabricated.

## 8. Status after recovery and activation (JARVIS-002)
All 23 mandatory skills and Ponytail family members were found on the owner's workstation. Those with a known source and license are in `skills/originals/`. Ponytail equals public commits byte for byte.

The eight WP skills (canonical-evidence-audit, pr-evidence-reconcile, runtime-authority-boundary-review, session-handoff-compact and the four named `wp-`) have no recorded author or license, so they stay private on the workstation, with the digests in `config/engineering_capabilities.json`. The table names what runs in their place; no text was taken from them.

Two groups differ from the installed files and their digests: a personal folder name was removed from the `PROVENANCE.json` of `icm-architect` and the three Spec-Kit skills, and the Codex copies of `code-simplifier` and `prompt-optimizer` now say that they were modified, as Apache-2.0 asks.

| Obligation | What runs in JARVIS | Evidence level |
|---|---|---|
| objective-delivery | itself, loaded by the lead | V |
| WP Predraft Inspector, WP Readiness Preflight, WP Minimum Test Plan, Spec-Kit tasks | `plan-dependent-steps`, planner | V: file read in a real planner job |
| Spec-Kit specify, plan | the objective's event body holds outcome, contract and acceptance; originals not run | equivalent by document, no skill load |
| Ponytail | original, maker | V |
| Systematic Debugging, Post-Patch Validation | `repair-root-cause`, maker after feedback | V |
| Verification Before Completion, Canonical Evidence Audit, WP One-Shot Review, PR Evidence Reconcile | `review-exact-head`, checker, together with the runner's own test, lint and head checks | V |
| Ponytail Review | original, checker | V |
| Runtime Authority Boundary Review | `review-boundaries`, checker, when the task mentions untrusted text, secrets or permissions | V |
| ICM | small root files, detail opened on demand; the original aims at building new workspaces | equivalent by structure |
| Session Handoff Compact, MIRROR, ADOPT LOOP 2.1-R | `docs/STATE.md`, `docs/MIRROR.md`, `docs/ADOPT_LOOP_2_1_R.md` | equivalent by document |
| Prompt Optimizer, code-simplifier, Doc Coauthoring | recovered or available, not used: no measured need, and Ponytail Review covers simplification | skipped |
| Ponytail audit, debt, gain, help | recovered, not used | skipped: only for tasks that ask for them |

Why equivalents for WP: the originals call scripts and paths of the trading repositories. Running them here would mean reading those projects, which stay isolated.

V means that a real worker's command printed the skill's text (`evidence/jarvis-002/*/skill-receipts.json`). It is not proof of benefit. A means a shown effect on an accepted result; no skill is claimed at A yet.

## 9. Assessment and routing (2027-01-01)
Where this section differs from an earlier one, this one wins. Per-capability records, including skills installed since the baseline, are generated into [SKILL_RECORDS.md](SKILL_RECORDS.md) from `config/skill_assessment.tsv`. Families, Context7, bundles and recommendations are in [SKILL_ASSESSMENT.md](SKILL_ASSESSMENT.md). Development routing is `scripts/route.py` with `config/routing.json`; runtime routing stays `jarvis/skills.py` with `config/skills.json`.
