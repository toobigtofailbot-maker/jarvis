# JARVIS
A guarded way to let AI workers build software. [Hermes](https://github.com/NousResearch/hermes-agent) v1.1.2 owns the task list. This repository adds what Hermes lacks: one authenticated way in, isolated workers, checks that do not depend on a model, a separate checker, and tested tool adoption.

An objective goes in; JARVIS plans it, a worker builds it in its own worktree, fixed checks and a second worker examine the exact commit, defects go back for repair, and accepted work waits on a branch for a person to merge.

- What is true now and what is next: [docs/STATE.md](docs/STATE.md)
- Run it: [docs/OPERATIONS.md](docs/OPERATIONS.md)
- Delegating small tasks to free models: [docs/FREE_MODELS.md](docs/FREE_MODELS.md)
- How it works: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/AUTHORIZATION.md](docs/AUTHORIZATION.md)
- What has been shown and what has not: [docs/VERIFICATION_LEDGER.md](docs/VERIFICATION_LEDGER.md)

Test: `python scripts/verify.py` (needs Docker and Python 3.14). Not deployed to production.

## License
Project-owned material is licensed under [Apache-2.0](LICENSE). Third-party material keeps its own license, and some material is not covered at all: see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
