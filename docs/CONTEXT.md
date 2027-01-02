# docs - what is true, decided and required

Open one file for one question. Facts have one home; other files link to it.

| Question | File |
|---|---|
| What is true now and what is next? | [STATE](STATE.md) |
| How is it built, and where are the boundaries? | [ARCHITECTURE](ARCHITECTURE.md) |
| Who may do what, and what enforces it? | [AUTHORIZATION](AUTHORIZATION.md) |
| Why is it this way, and when would that change? | [DECISIONS](DECISIONS.md) |
| How do I run, repair, back up or use memory? | [OPERATIONS](OPERATIONS.md), [RUNBOOKS](RUNBOOKS.md) |
| What has been shown, and what has not? | [VERIFICATION_LEDGER](VERIFICATION_LEDGER.md) |
| What did we expect and learn? | [MIRROR](MIRROR.md) |
| What comes later? | [ROADMAP](ROADMAP.md) |
| What may go to a free model, and how? | [FREE_MODELS](FREE_MODELS.md) |
| How is a tool adopted? | [ADOPT_LOOP_2_1_R](ADOPT_LOOP_2_1_R.md) |

History, only when asked for: [OBJECTIVE_001](OBJECTIVE_001.md), [BOOTSTRAP_PROMPTS](BOOTSTRAP_PROMPTS.md), [REVIEWS](REVIEWS.md). Search the 100 KB [skill registry](JARVIS_MASTER_SKILL_REGISTRY.md); never load it whole.

Changed by: whoever finishes an objective updates STATE, the ledger and MIRROR. Check: `python -I _tools/links.py --skip originals` (the vendored originals are kept as published).
