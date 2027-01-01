# Operating the runtime

State lives in `.state/` (tokens, worker logs, worktrees; never in Git) and in the Docker volume `jarvis_control` (Hermes boards and the ingress ledger).

## Start
1. `python scripts/stack.py build`, then `python scripts/stack.py up`. The gateway listens on `127.0.0.1:8787` only.
2. Workers: `npm ci --ignore-scripts` in `tools/workers`, then sign in once, each in a home of its own: Codex as below, Claude the same way with `.claude-jarvis`, `CLAUDE_CONFIG_DIR` and `claude auth login` (or `JARVIS_CLAUDE_CONFIG_DIR`). API-key logins are refused.
   Workers are started without your settings, hooks, plugins, connectors, memory or skills. Codex workers use only a home of their own, `.codex-jarvis` in your user folder (or `JARVIS_CODEX_HOME`), and never your `.codex`: Codex cannot be told to skip a personal config, `AGENTS.md` or `.env` in the home it runs from. Nothing of Codex starts until that home exists; sign it in once. In PowerShell: `New-Item -ItemType Directory -Force $HOME\.codex-jarvis`, then `$env:CODEX_HOME="$HOME\.codex-jarvis"; tools\workers\node_modules\.bin\codex login`, then close that window. Not covered: a worker command can still read ordinary files of this user and list installed programs (only a separate OS user or container stops that); the CLIs' own request headers name the OS and an installation; and Claude Code puts the signed-in account's email address into its request, with no switch to turn that off.
3. Lint capability: `python -m jarvis.capability restore`.
4. Nothing to set for the budget. Each objective may use 15 worker jobs plus 12 per step, which covers three full rounds and a few failures. Before every job the runner also asks Codex how full the subscription is, and pauses at 95% (`pause_at_percent` in `config/runner.json`) or when more use would have to be paid for. It cannot stop a running job: one that starts just below the limit may pass it, so keep paid credits switched off in the provider's account. To give one objective another cap, or to stop it with 0: `POST /v1/budget {"period": "<objective id>", "cap": N}` with the operator token.
5. Submit: `POST /v1/events {"source", "event", "payload": {"title", "body", "objective": true}}` with the ingress token.
6. `python -m jarvis.runner --base <branch> --model <model>`. It first proves that worker commands cannot read the control tokens or write runtime state, and refuses to run otherwise. Exit code 75 means "not now": quota or budget is used up, the CLI is signed out, or Docker or a capability is missing. Fix that and run the same command again. Accepted work is on branch `jarvis/<objective id>`; nothing is merged or pushed.
7. `python -m jarvis.report` prints what needs you, what is in progress, what was accepted and the latest lessons. `python scripts/usage.py` prints tokens and time by role.

## Skills for workers
- `config/skills.json` lists what a worker may be offered: digest, roles, trigger. The files are in `.agents/skills` (Codex) and `.claude/skills` (Claude Code), byte-identical. A worker gets at most three names with purposes and opens the files itself.
- Every job writes `.state/jobs/<job>/skills.json`. `loaded` is true only when a command of that session printed every line of the skill. It does not show that the advice was followed.
- A planner's, maker's or checker's result counts only once every offered skill shows as loaded. Otherwise the same session is asked once more for all of them (job `<job>s`, paid from the job budget and retried like any job). The receipt then lists them as `reminded`. If a skill is still unread, or use cannot be read from the logs, the task is blocked; a planner's objective stays unplanned and is planned again at the next runner start. A job whose `always` skill is missing or differs from the registry does not run. A quota or budget pause before the follow-up repeats the whole job later.
- Change or revoke one: edit the file, set its new digest or `"status": "revoked"` in the registry, and merge. A changed file with an old digest is refused.
- A checker may ask for up to three probe scripts. They run on the exact commit, without network, and cost one more worker job.
- `python scripts/evidence.py <task id> <folder>` exports one objective's tasks, runs, verdicts, order, usage and skill receipts, without prompts or transcripts.

## Recover
| Symptom | Action |
|---|---|
| Gateway or host died | `stack.py up`. Unknown effects are reconciled from Hermes at start; `/healthz` shows how many. |
| Runner died | Run it again. It resumes its claim, stops an orphaned worker and continues that session. |
| `503 unknown` from ingress | Send the same event again. |
| `409 ambiguous`, or an event stays unknown | Several native tasks carry one key, so something bypassed the gateway. Inspect with the operator token, archive the extras, then restart. |
| Task `blocked` | Read its last run summary: the repair limit was reached, a worker failed three times, or it made something that is not allowed. `POST /v1/tasks/<id>/unblock` with the operator token gives it a fresh repair budget. An objective continues at the head it last handed off; a step starts again from the accepted work. |
| `blocked`: the job budget is used up | Raise this objective's cap (step 4 above), then unblock the task; feedback from reviews is kept. After a second such stop Hermes files the task under `triage`, and unblocking sends it to the maker, which can repeat finished work, so raise the cap generously the first time. Other objectives go on meanwhile. Restarting many times while the subscription is exhausted also uses it up when Codex does not report its usage. |
| Objective stays in `triage` | Its plan was rejected; the reasons are in `.state/jobs/<id>.rejected-plans`. Each start of the runner tries one new plan. |
| `all predefined address pools have been fully subnetted` | Docker has about 30 networks in all and a full test run needs 15. Remove unused stacks. |
| Token exposed | `stack.py rotate maker-a`. The old token stops working when the gateway restarts. |
| Capability suspect | `python -m jarvis.capability disable <id>` or `revoke <id> <reason>`. Revocation is permanent for that version. |

## Back up, restore, roll back
- `stack.py backup FILE` runs online. `stack.py --stack NEW --port PORT restore FILE` works only on empty state. Encrypt the file before it leaves the host; it contains task text.
- Runtime rollback: check out the previous commit, then `stack.py build` and `stack.py up`. Ledger tables only gain columns, so older code still reads them. Take a backup first.
- Work rollback: accepted work is an ordinary branch until someone merges it.

## Dedicated server (prepared, not provisioned)
The same compose file is the deployment unit. On Linux the runner stops a worker's process group; a background process that starts its own session escapes that (on Windows a job object also holds such processes). Close it, for example with a cgroup per job, before real workers run there. Before first use:
1. Supported Linux, Docker Engine, SSH keys only, firewall default-deny. No port needs to be public; reach the gateway over SSH forwarding.
2. Use native Linux, not Docker Desktop: only there does the gateway network have no route out (`test_gateway_has_no_route_out`).
3. Give each project's worker its own OS user, home and `CODEX_HOME`, and sign in there. On this workstation Codex runs commands as its own Windows sandbox user, but that one user serves every project. Claude Code has no such sandbox on Windows, so the runner refuses it here.
4. `python scripts/verify.py` must pass on that host, followed by a 24 h soak (B10), an off-host encrypted restore (B09) and an external watchdog on `/healthz` (B12).

## Skill routing in Codex sessions
- Codex reads project hooks from the main checkout, even when you open a linked worktree. Trust them with `/hooks` there (or in a separate clone) once that checkout has `.codex/hooks.json`. Until then run `python scripts/route.py "<task>"` first, as `AGENTS.md` says; nothing holds the session to it.
