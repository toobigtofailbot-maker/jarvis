---
name: runtime-authority-boundary-review
description: "Review a named Polymarket or CPW diff for research-to-runtime, credentials, order or capital boundary crossings."
metadata:
  version: "1.0.0"
---

# runtime-authority-boundary-review

User-scope advisory helper for Polymarket Strategy Lab and Crypto Perp Wedge.

## Resolve authority

Run `python -B <skill-base-dir>/scripts/inspect.py --repo-root <working-root>` to locate current native sources read-only. Explicit repository selection can use `--expected-repo polymarket|cpw`; identity conflicts stop. Read the reported native paths and the active WP; [routes](references/routes.json) are source locators, not frozen policy or readiness certificates. In CPW, read current status before its startup adapter; do not invent a CODEX_START_HERE.md if absent. Repository-specific startup order and current merged truth win over this helper.

## Task

Trace data and control flow to credential reads, authenticated clients, schedulers, order/OMS, risk and live paths. Check explicit package authorization for every boundary; a workbench, paper or migration note cannot promote runtime authority. Report and stop on any unapproved crossing.

## Output and stopping rule

Give the observed evidence, limits, concrete issue and next authorized step. The locator reports hashes and Git facts only: `SOURCE_LOCATED` grants no authority and is not a readiness result. Treat missing source, wrong repo, missing active package, stale evidence or protected scope conflicts as a stop for dependent work; continue only independent safe inspection. Never change repository policy, manufacture validators/certificates, run trading, access secrets, post messages or modify PRs. Approved package validations, protected boundaries and human approval remain native repo authority.
