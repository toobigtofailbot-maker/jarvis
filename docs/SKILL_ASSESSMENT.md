# Skills assessment and routing, 2027-01-01

One record per capability is in [SKILL_RECORDS.md](SKILL_RECORDS.md). This page is what to do with them.

Words used here: **installed** means the files are on the host; **opened** means a log shows it was called or read; **measured** means a matched test showed an effect. Opened is not benefit.

## In short
- Context7 now has real receipts in Codex, and receipts from earlier JARVIS sessions were recovered. Claude Code gets it from `.mcp.json` after you approve the server once.
- The JARVIS runtime already routes its own few skills and records loading (`jarvis/skills.py`). Development sessions had no routing. They now have `scripts/route.py`, driven by `config/routing.json`, with hooks that hold a session to it. Workers are not covered by the hooks.
- Most installed skills do not appear as opened in the JARVIS logs that could be read. Many are for web design or for your trading projects and should stay out of JARVIS.
- Only Ruff has a measured benefit (8 of 8 seeded defects against 5 for pyflakes and 1 for a syntax check). For every other capability the benefit is unknown.

## Context7

**What it does.** Context7 keeps an index of library documentation taken from repositories and websites. It offers two tools. `resolve-library-id` turns a name into an id such as `/websites/sqlite_docs` and lists candidates with a snippet count, source reputation and score. `query-docs` takes that id and one narrow question and returns the matching snippets with their source links. The library name, the id, the query and the version leave the machine, so none of them may carry private text.

**How to use it.** Ask in plain words, for example "use context7: how does FTS5 bm25() rank?". Pick the official or highest-reputation candidate. Ask one concept per query. Pass `version` when the project pins one (JARVIS pins Codex 0.180.0 and a Hermes commit). Check anything that decides a design against the linked official page, because the index is a snapshot and how often it refreshes is not published.

**Cost and limits** ([plans page](https://context7.com/docs/plans-pricing), read 2027-01-01). A free account has 1,000 calls a month, then stops, with 20 a day after that. Without a key it works at a lower, unpublished rate. JARVIS uses it without a key: no account was created and nothing is charged. Pro is $10 a seat a month and was not bought.

**Recurring use.** Adaptive, by the owner's decision of 2027-01-01. The router requires `context7` when the session edits files and the task is an upgrade or migration, depends on a version or a changed or deprecated API, quotes a failure that looks like one, involves unfamiliar or uncertain functionality, or conflicting documentation (the `library` stage in `config/routing.json`). Other mentions of a library, SDK, framework or tool only offer it. The word patterns cannot know what a session finds unfamiliar: use it then without being told.

**If it fails.** Use the official documentation and write down that Context7 was not used and why.

**Receipts** (`evidence/skills/context7/`):

| Question | Library id | Decision it supported |
|---|---|---|
| How do Codex hooks block a stop, and are they trusted? | `/openai/codex` | Codex project hooks need `/hooks` trust, so Codex enforcement waits for you |
| What does `--strict-mcp-config` skip? | `/websites/code_claude` | JARVIS Claude workers pass this flag, so adding `.mcp.json` to the repository gives them no new server |
| Which way does FTS5 `bm25()` rank, how are weights passed? | `/websites/sqlite_docs` | Lower is better and weights are positional. This is what the memory search in pull request 8 relies on; that code was not checked here |

Earlier sessions (old account, claude.ai connector) made their own queries; they are listed with dates and result sizes in `evidence/skills/context7/earlier-sessions.json`. They bear out the J003 report's claim that the lead used Context7 for SQLite and Hermes documentation.

**Against plain search.** The Context7 answers were about 6,800 characters for the SQLite question and 11,300 for the two Claude Code ones. The official pages are about 53,000 bytes (Claude Code CLI reference) and 216,000 (FTS5). But searching the CLI page for the known flag name returned 675 bytes (`evidence/skills/context7/baseline.json`). These are sizes only, not a matched test of tokens, accuracy or the same question answered both ways. The guess to test is that Context7 saves reading when you do not know where the answer is, and costs more than a search when you do.

**A fault to know about.** In the first Codex run the model also called the computer-use tool, which returned the list of applications on this computer to the model, although the run was read-only. The Codex sandbox does not cover plugins. Unattended runs should pass `--ignore-user-config`, as JARVIS workers already do; the second run did and stayed inside Context7.

**In the runtime.** Not added. Workers have no network tools by design. A later step could give Hermes a scoped documentation lookup as an admitted capability, with public library names and queries only.

## The other families

- **Ponytail** ([source](https://github.com/DietrichGebert/ponytail), MIT). Read what the change touches, then stop at the first thing that works: skip it, reuse it, standard library, platform, installed dependency, one line, then minimum code. `ponytail` is for making and `ponytail-review` for checking; both are among the most opened skills in JARVIS. `audit` looks at the whole repository, `debt` lists deliberate shortcuts; neither appears in these logs, and both fit between objectives. `gain` and `help` are reference cards, not for routing. Levels lite, full and ultra are settings of one skill.
- **Superpowers** ([source](https://github.com/obra/superpowers), MIT). A pack of method skills: brainstorm, write a plan, test first, debug by root cause, verify before claiming, use subagents, review. Only `systematic-debugging` and `verification-before-completion` are installed, as pinned copies without the pack's hooks. Keep those. The rest overlaps Spec-Kit, Ponytail and `objective-delivery`; try `test-driven-development` alone if tests keep arriving late.
- **Caveman** ([source](https://github.com/JuliusBrussee/caveman), pinned v5.1.0). Shortens what the model says while keeping technical facts. It does not shorten what the model reads, which is most of the usage in these sessions (the two Codex runs above read 65,000 and 246,000 input tokens and wrote under 700). Its author's headline saving is for output tokens only, and it was not measured here. Use it for status chatter, never for reports to you, reviews or evidence.
- **Composio** ([source](https://github.com/ComposioHQ/composio)). One connection that reaches many apps, with sign-in handled by Composio. Not installed anywhere. It would put a third party between JARVIS and your accounts, so adopt it only for a named app that has no simpler connector, with your consent. Pricing seen in third-party pages was inconsistent and is not repeated here.
- **Apify Store.** Ready-made web scrapers paid by use. Not installed. No objective needs it.
- **Spec-Kit** ([source](https://github.com/github/spec-kit)). Write what and why, then the technical plan, then ordered tasks, then cross-check them. Logs show `specify`, `plan` and `tasks` opened once. Never use `speckit-implement`: Hermes owns tasks.
- **ICM** ([source](https://github.com/RinDig/icm-architect)). Structure is the context: a small index, a contract per folder, detail opened on demand. Used for JARVIS-003 in pull request 8. Its reported cold-walk result showed no saving for Claude, on one run per side.
- **SkillOpt and TokenEconomizer.** Microsoft experiments: one proposes skill edits and gates them on scores, the other finds unused skills and repeated failures. Not installed. Earlier offline trials found SkillOpt can accept an edit that widens authority, and TokenEconomizer's loop guard would have saved nothing on 102 good jobs. Keep them as experiments.
- **FreeLLMAPI.** Merged as `python -m jarvis.delegate`. Right for drafting and summarising public JARVIS text. Not used in this assessment: it runs against the live runtime, which this work was told not to touch. The older user-level `freellmapi` Codex skill duplicates it.
- **Testing and security.** `review-exact-head`, `review-boundaries` and `ponytail-review` carry review today; `security-review` is recommended and does not appear in the logs. Not seen in the logs and worth trying on their real trigger: `property-based-testing` (memory record parsing), `secret-serialization` (new credential fields), `gha-security-review` (workflow changes), `mutation-testing` (judging a suite).
- **The eight `wp-` style skills.** Written for the trading repositories and without a recorded license, so their text stays private. JARVIS skills do their jobs: `plan-dependent-steps`, `review-exact-head`, `review-boundaries`, `docs/STATE.md`.

## Bundles

| Work | Load | Add when it applies | Evidence expected |
|---|---|---|---|
| Any change | objective-delivery, ponytail | caveman for chatter | diff and checks |
| Planning | plan-dependent-steps | speckit specify, plan, tasks; icm-architect | acceptance list |
| Libraries, APIs, CLIs | context7 | microsoft-docs | library id, query, decision |
| Debugging | systematic-debugging, post-patch-validation | variant-analysis, fp-check | failing then passing case |
| Security or authority | security-review | gha, secret, semgrep, dependency audit | findings or none, negative test |
| Tests | none forced | property-based, mutation | test run |
| Review | ponytail-review, review-exact-head | differential-review, spec-to-code | verdict on an exact commit |
| UI | frontend-design | web-design-guidelines, playwright-cli | screenshot |
| Documents | doc-coauthoring | | reader check |
| Finishing | verification-before-completion | | command output |

**Where each applies.** Development (Claude Code and Codex) uses the table above. The runtime (Hermes workers) uses only `config/skills.json`, at most three skills per job, admitted by digest. A skill moves from development to runtime only through that registry and a test. Where a record says B for a skill that is not in it, the runtime does that job with an equivalent listed there (`equivalent_of`) or, for the Hermes audit skill and Ruff, outside skill routing. Design, web and other-project skills belong in neither for JARVIS.

## How routing is enforced
- A `UserPromptSubmit` hook routes each prompt and records what the route requires (`runs/routing/<session>/state.json`).
- A `Stop` hook checks the session log. If the session edited files and a required skill was not opened, the session is sent back with the list. A `skipped <name>: <why>` line no longer replaces the skill; the reason is kept in the record. This happens twice; the third time it may stop and the record says `unmet`. Your own instruction does set skills aside, and the record says `waived`. It has to stand alone as the whole prompt, or as its first or last paragraph, such as "Open no skills." or "Skip ponytail."; the same words inside other text do not count. It covers the changes made in answer to that prompt, not earlier or later ones. A live test showed why: a session excused all three required skills with one line each and finished.
- Required: `objective-delivery` and `ponytail` always; `context7` for the cases listed under Context7 above; `systematic-debugging` for failures; `security-review` for authority and secrets; `ponytail-review` for reviews; `verification-before-completion` when finishing.
- Claude Code reads the hooks from `.claude/settings.json`, Codex from `.codex/hooks.json`. Codex runs project hooks only after you trust them with `/hooks`. Until then Codex has only the line in `AGENTS.md`. In a linked Git worktree Codex takes hooks from the main checkout's `.codex` folder, not the worktree's (seen with 0.180.0, whose source says the same), so every worktree is routed once the main checkout's branch has this file and you have trusted it, and none before. A worktree on a branch without `scripts/route.py` gets no route and no error.

**What has been verified.** Unit tests, and a replay of the hook commands on one real Claude Code log and one real Codex log (`evidence/skills/hook-replay.json`). Claude Code in the desktop app has since fired both hooks and called Context7 for the route; no file changed in that session, so nothing was blocked (`evidence/skills/context7/claude-desktop-hooks.json`). Codex has not been seen firing them.

**What this does not enforce.** JARVIS workers run with hooks off, so worker runs are not covered: their skills are chosen by `jarvis/skills.py`, which records whether each was loaded and blocks nothing. A session that changes files only through shell commands is not detected as having changed them. Opened is not applied. A person can turn hooks off.

**Workers and these hooks.** Workers start with hooks and project settings off (`jarvis/worker.py`), so a worker does not run a hook script from its own checkout.

## How discovery works
- `--usage` reads this project's local Claude Code and Codex logs and lists what was opened or called. A read that failed still counts. Of other projects it reads only the first lines of each log, at most 20, to learn the folder.
- `--discover` lists installed skills the registry does not know, including plugin and built-in ones. They are not written to the public registry until someone assesses them. `--discover --upstream` asks GitHub whether pinned sources moved. The prompt hook does the same a little at a time: at most three sources that have not been asked for seven days, within about five seconds, and it says so once for each new commit. It sends only the public repository address, keeps its record in `runs/upstream.json`, and installs or updates nothing. `SKILL_UPSTREAM=off` stops it.
- After adding a skill: add a line to `config/skill_assessment.tsv`, run `python scripts/skills_manifest.py`, and follow `ADOPT_LOOP_2_1_R.md` before relying on it.

The matching is by keywords. It can offer too much or miss a need. Rollback: remove the `hooks` entry, `.codex/hooks.json` and `.mcp.json`.

## The 76 bundled plugin skills
These ship with Codex plugins and Codex itself. Each has a record in [SKILL_RECORDS.md](SKILL_RECORDS.md). None appears as opened in JARVIS, so none has a measured benefit.

| Group | Decision | Why |
|---|---|---|
| Public equity research (23) | keep out of JARVIS | your finance work; JARVIS imports no financial authority |
| Office templates (20) | keep out | layouts, used when you ask for one |
| Documents (6) | keep | the way to produce Word, PDF, slide and spreadsheet files |
| GitHub (4) | do not use in JARVIS | `gh` and the project rules cover it; `yeet` skips independent review |
| Pages (5), pets (3), sites (2), media (2) | keep out | unrelated to engineering; schedules and publishing would add authority |
| Desktop and cloud (4) | keep out of unattended runs | they reach the desktop or a browser |
| Codex system (4), plugins, planning, charts | use when asked | never let an unattended run change Codex's own settings |

**Measured cost.** A trivial Codex run took about 18,200 input tokens with your settings and 13,800 without your settings and rules, so roughly 4,300 tokens a session come from your personal configuration (two runs each, `evidence/skills/codex-config-overhead.json`). That covers skills, plugins and other settings together; the share of each was not isolated. Codex also warns that it shortens skill descriptions to fit its budget. Turning off the finance, template, pets and Pages plugins is the obvious thing to try, and it is your setting to change.

Upstream on 2027-01-01: ICM, Addy Osmani, TokenEconomizer and OpenAI's skills are at the pinned commit. Ponytail and Superpowers are only partly: the default branch matches some of the pinned skills, and others are pinned at older commits. Caveman, Spec-Kit, SkillOpt, Anthropic, Sentry, Trail of Bits, Vercel, OpenAI Codex and Compound Engineering have moved. Nothing was updated; a move is a reason to read the change.

## Recommended next
1. Approve the Context7 server when Claude Code asks, and trust the project hooks in Codex with `/hooks`.
2. Use `ponytail-audit` and `ponytail-debt` once pull request 8 is merged.
3. Try `property-based-testing` on the memory record parser.
4. Run one matched comparison of Context7 against official-page search on a few real JARVIS questions, counting tokens and wrong answers. Do the same for Caveman only if output tokens matter.

Not recommended now: Composio, Apify, the full Superpowers pack, Compound Engineering, any paid plan.

## Not known
Use by Claude Code cloud sessions and in the old account's threads. Whether any skill changed the quality of an accepted result. Context7's refresh schedule. The per-skill behaviour of Hermes's 185 bundled skill files. The Claude Code command line could not sign in headless here; the Claude Code receipt for Context7 comes from the desktop app.

## How routing learns from results
Only the required skills are gates; everything else is offered. A measured result goes in the capability's row in `config/engineering_capabilities.json`, the existing registry:

```json
"results": [{"size": "medium", "evidence": "evidence/...", "date": "2027-01-01",
             "with":    {"runs": 12, "accepted": 11, "tokens": 610000, "seconds": 130, "rework": 0},
             "without": {"runs": 12, "accepted": 11, "tokens": 580000, "seconds": 70,  "rework": 0}}]
```

`size` is `small`, `medium` or `complex`; `accepted` counts runs accepted by a check the maker did not write; `tokens`, `seconds` and `rework` are means per run. A row counts only when it is not `small` and each arm has at least 10 runs. The one thing results change: a capability that every counted row shows as no better and dearer stops being offered. Required skills and the `gates` list in `config/routing.json` are never changed by results. Nothing is recorded there yet.

## Cloud sessions and where to run a task
A cloud thread of a Claude Project loads the repository's `CLAUDE.md` and skills, but runs none of its hooks and loads no `.mcp.json` server ([docs](https://code.claude.com/docs/en/claude-projects); seen 2027-01-01). So in the cloud:
1. Run `python3 scripts/route.py "<task>"` first and open each required skill with the Skill tool. Context7 is the account connector.
2. Nothing holds the session to it. To check, another session saves its events (`list_events` with its session id, `kinds=["assistant"]`, every page) and runs `python3 scripts/route.py --receipt "<task>" --events page*.json`. A session's own list of what it used is a claim, not a receipt. The receipt counts `Skill`, `Read` of a `SKILL.md` and Context7 calls; it does not show that a call succeeded or was applied, and pages from other sessions or earlier tasks would count, so give it only that task's session. A required skill the repository does not hold is listed as `unavailable`. No transcript is kept on the cloud machine's disk.

`python3 scripts/route.py --where "<task>"` says where to run a task and what to fall back to. It starts and schedules nothing; Hermes remains the task system. Ask it **before** the task text or its data goes anywhere.

| Kind | Place, then fallback |
|---|---|
| Private data (declared, worded as private, or flagged by the send screen) | workstation Claude only; otherwise wait |
| Not declared `--data code` | workstation Claude only |
| Needs Docker, Hermes, Codex workers or local files | workstation Claude, Codex (only with `--data code`) |
| Draft or summary declared `--data code --shareable` | FreeLLMAPI, cloud, workstation |
| Review | cloud, Codex, workstation |
| Anything else | cloud, workstation, Codex |

Nothing is recommended off the workstation unless the caller declares `--data code`: the task and all it reads are source, public text or made-up test data. Word patterns cannot recognise every private task; they only add caution, and they keep such wording away from free models even when declared. `--without local` means the workstation is away, which also removes Codex and FreeLLMAPI. No place in the list is paid; whether paid extra usage is off is an account setting this code cannot read.

**Shared allowance.** One promotional credit and one weekly allowance serve all the owner's projects, and nothing here can read either. The answer includes `parallel`, how many substantial threads JARVIS should run at once: 5 while `where.allowance.mode` in `config/routing.json` is `promo`, 2 once someone sets it to `conserve`, passes `--conserve`, or the promotion's end date passes. In conserve, finish and consolidate, and start no research that is not needed. Nothing ever moves to paid usage.

Quality is handled by the kind (judgement is never sent to a free model), cost by the order. Docker does run in a cloud machine when `dockerd` is started by hand, but the JARVIS images, Hermes state and Codex sign-in are on the workstation.
