---
name: pr-evidence-reconcile
description: "Reconcile posted PR evidence against exact head, checks and approvals for a named Polymarket or CPW PR."
metadata:
  version: "1.0.0"
---

# pr-evidence-reconcile

User-scope advisory helper for Polymarket Strategy Lab and Crypto Perp Wedge.

## Resolve authority

Run `python -B <skill-base-dir>/scripts/inspect.py --repo-root <working-root>` to locate current native sources read-only. Explicit repository selection can use `--expected-repo polymarket|cpw`; identity conflicts stop. Read the reported native paths and the active WP; [routes](references/routes.json) are source locators, not frozen policy or readiness certificates. In CPW, read current status before its startup adapter; do not invent a CODEX_START_HERE.md if absent. Repository-specific startup order and current merged truth win over this helper.

## Task

Read actual posted PR body, exact current head, changed files, check timestamps and approval state using read-only tools. Local drafts are not posted evidence; stale or unavailable checks remain unknown. Follow native evidence modes; report contradictions without posting comments or modifying PRs.

## Output and stopping rule

Give the observed evidence, limits, concrete issue and next authorized step. The locator reports hashes and Git facts only: `SOURCE_LOCATED` grants no authority and is not a readiness result. Treat missing source, wrong repo, missing active package, stale evidence or protected scope conflicts as a stop for dependent work; continue only independent safe inspection. Never change repository policy, manufacture validators/certificates, run trading, access secrets, post messages or modify PRs. Approved package validations, protected boundaries and human approval remain native repo authority.
