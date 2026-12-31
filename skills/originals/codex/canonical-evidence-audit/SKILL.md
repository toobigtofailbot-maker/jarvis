---
name: canonical-evidence-audit
description: "Audit provenance, denominators, timestamps and replay identity for named evidence in Polymarket or CPW."
metadata:
  version: "1.0.0"
---

# canonical-evidence-audit

User-scope advisory helper for Polymarket Strategy Lab and Crypto Perp Wedge.

## Resolve authority

Run `python -B <skill-base-dir>/scripts/inspect.py --repo-root <working-root>` to locate current native sources read-only. Explicit repository selection can use `--expected-repo polymarket|cpw`; identity conflicts stop. Read the reported native paths and the active WP; [routes](references/routes.json) are source locators, not frozen policy or readiness certificates. In CPW, read current status before its startup adapter; do not invent a CODEX_START_HERE.md if absent. Repository-specific startup order and current merged truth win over this helper.

## Task

Trace each claim to an exact artifact and source/version. Check denominator definitions, time ranges, missingness, UTC conventions, hashes, idempotency and replay/restart identity. Preserve unknown states and distinguish advisory artifacts from canonical authority.

## Output and stopping rule

Give the observed evidence, limits, concrete issue and next authorized step. The locator reports hashes and Git facts only: `SOURCE_LOCATED` grants no authority and is not a readiness result. Treat missing source, wrong repo, missing active package, stale evidence or protected scope conflicts as a stop for dependent work; continue only independent safe inspection. Never change repository policy, manufacture validators/certificates, run trading, access secrets, post messages or modify PRs. Approved package validations, protected boundaries and human approval remain native repo authority.
