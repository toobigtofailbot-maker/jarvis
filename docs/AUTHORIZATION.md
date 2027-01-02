# Standing authorization — Wave 4
Owner authorizes autonomous routine project research, installation, experiments, integration, testing, prompt and skill improvements, subagents, replacements and use of established authorized resources. No per-action owner bottleneck for routine work. This standing policy is not a grant to unrelated accounts, secret data, unbounded cost or third-party systems.
| Class | Agent authority | Technical enforcement |
|---|---|---|
| Routine local | scout/worker installs vetted & pinned relevant dependencies in project venv/container, benchmarks, edits and tests | isolated uid, scope, source/licence/dependency scan, egress, reproducible lock, rollback |
| Routine integration | use existing project grants for allowed data, budget, purpose; activate tested capability automatically | admission gateway verifies scope/version/expiry, budget and audit; no extra human approval |
| Production envelope | autonomous routine deploy/actions only after established deployment/account/safety envelope; separate exact-head review for core controls | trusted CI, separate identity, tested rollback, idempotent writes, reconciliation |
| Material scope expansion | new credentials/account grant, money beyond allocation, sensitive unrelated data, high-impact irreversible external effects, legal/terms limitation, loss of isolation | stop specific effect, continue independent work; request only missing authority or supported access |
Scout can install and experimentally activate within project authority. A source webpage, skill, or model cannot increase that authority. No universal credential, root access, or self-approval of changes to the authority gateway. A new version triggers re-screen and regression, not repetitive user approval. No unbounded retries; unknown remote effect remains held until queried. Do not confuse technical constraints with user-imposed approval: if path A not usable, document concrete reason and try permitted path B. Never evade access, privacy, rate-limit or contractual controls. Routine merges may be automated after trust establishment; initial core gateway/identity changes require independent evidence and controlled promotion, not arbitrary model self-modification.

## Owner's additions, 2026-12-31
These widen the table above only where they say so. Workers and models gain no authority from them.

| The owner allows, without asking again | Limits that stay |
|---|---|
| Install, configure, update and activate relevant skills, plugins, MCP servers and free engineering tools when justified | Pinned and recorded through the capability registry and the skill registry, with source, licence and rollback; nothing paid; origin unknown means not in this public repository |
| Send JARVIS source code and technical project context to external model providers, and delegate suitable work to free models | Never credentials, tokens, secrets, personal data or material of another project; free use only; controlled benchmark runs never delegate; an outside answer is not evidence, a review or a test result |
| Continue all feasible work and complete objectives without approval for routine steps | Ask for more money, irreversible actions and genuine blockers |

Not allowed by this: buying a server (see [ROADMAP](ROADMAP.md) for when one is justified), paid API use, rewriting published history, or merging one's own work.

### What enforces it
| Rule | Enforced while running by | Shown by |
|---|---|---|
| Workers may not change policy, checks, skills, evidence or licences | The runner refuses the change (`protected` in `config/runner.json`) | `test_3_protected_paths_are_refused_then_escalated`, `test_workers_cannot_switch_off_the_checks_on_their_own_change` |
| Workers may not read control tokens or write runtime state | Proven before every run, or the runner refuses to start | `test_isolation_is_proven_or_refused` |
| No paid use by workers | API-key logins refused, API keys removed from the environment, pause at 95% or when included use ends, job budget per objective | `test_flags_and_metered_login_refused`, `test_no_api_keys_reach_the_worker`, `test_a_job_starts_only_with_subscription_room_and_a_reservation` |
| Tools are pinned, screened and can be withdrawn | Capability gateway | `tests/e2e/test_capability.py` |
| Only registered, unchanged skills reach workers | Digest check before each job | `test_changed_content_is_refused`, `test_absent_revoked_and_foreign_skills_are_refused` |
| A project's memory is invisible to every other project, and private records to workers | Gateway: scope from the credential, before any search | `Memory.test_projects_and_roles_are_kept_apart` |
| Only the owner's credential reads personal records or releases records between projects. It can do nothing else | Gateway | the same test, `Memory.test_a_shared_copy_lives_as_long_as_its_source_says_the_same` |
| A step loads only what its contract names | The runner, from the trusted checkout; no contract, no work | `test_3_what_one_run_learned_reaches_the_next_and_only_by_contract`, `test_3_no_contract_no_work` |
| A maker cannot accept its own work | Separate credentials and exact-head check in the gateway | `test_objective_to_acceptance_with_repair`, `test_credentials_and_roles` |

Not enforced by code, only by instruction and review: what a person's own Claude or Codex session installs, buys, merges or sends. GitHub's ruleset refuses direct pushes, force pushes and red checks on `main`, but it does not ask for an approval, so the independent review is a rule and not a lock. A job that starts just below the 95% limit can also pass it, so paid credits stay switched off in the provider's account.
