# jarvis - the code

One module, one job. Read the module's first lines and its test before changing it. The gateway runs in a container and alone touches Hermes; the runner runs on the host.

| Module | Job | Test |
|---|---|---|
| `gateway.py` | the only way in: who may do what | `tests/native/` |
| `hermes_bridge.py` | the only code that calls Hermes | `tests/native/` |
| `control.py` | ledger of intents, receipts and budgets | `tests/test_control.py` |
| `memory.py` | records, scopes, provenance, search | `tests/test_memory.py`, `tests/native/` |
| `context.py` | contract and memory for one job | `tests/test_context.py` |
| `runner.py` | claims, builds, checks, hands over | `tests/e2e/test_objective.py` |
| `worker.py` | runs a Codex or Claude Code job, contained | `tests/test_worker.py` |
| `skills.py` | offers skills and records their use | `tests/test_skills.py` |
| `capability.py` | adopts tools; the sandbox | `tests/e2e/test_capability.py` |
| `delegate.py` | sends small, shareable tasks to free models; not for workers | `tests/test_delegate.py` |
| `recall.py` | memory on the command line | `tests/e2e/test_objective.py` |
| `improve.py` | confirmed improvements become objectives | `tests/e2e/test_objective.py` |
| `report.py`, `diagnose.py`, `diagnostics.py` | what needs a person, and why | `tests/test_report.py`, `tests/test_diagnose.py` |
| `reconcile.py`, `reconcile_preview.py` | preview corrections to exported lessons | `tests/test_reconcile.py` |
| `clean.py`, `client.py` | safe display text; HTTP to the gateway | `tests/test_clean.py` |

Check: `python scripts/verify.py unit`, and all suites before a pull request.
