# JARVIS-002: what was shown, and what was not
2026-12-31. Numbers come from [pilots.json](pilots.json) and the exports beside it. The exact head, hosted checks and the final review are named in pull request 2, because a file cannot name its own commit.

## Result
JARVIS planned and completed two real objectives of two dependent steps each, with real workers and a separate checker. A third was not accepted, and neither was its single-worker twin. Every accepted objective needed three continuations by the operator, so it does not yet work alone.

| Run | Objective | Result | Jobs | Worker time | Input tokens (cached) | Output | Hidden tests |
|---|---|---|---|---|---|---|---|
| A | Runtime health, several steps | not accepted | 22 | 57 min | 10.3M (9.6M) | 47k | 11 of 11 |
| B | The same, one worker | not accepted | 5 | 18 min | 2.6M (2.4M) | 16k | 11 of 11 |
| C | Why is an objective stuck | **accepted** `0bc050f` | 37 | 109 min | 13.4M (12.7M) | 68k | 11 of 11 |
| D | Preview corrections to lessons | **accepted** `ae98782` | 33 | 108 min | 14.9M (14.2M) | 67k | 10 of 10 |

The hidden tests were written by the lead before the runs and never shown to workers. They passed on versions that the checker rightly rejected, so they are supporting evidence only.

## Limits that matter
- **Continuations.** After three rejected reviews a task stops. The operator may continue it, which gives three more reviews by the same checker under the same rules. Runs A, C and D had three continuations each, B none. Run A's last one ran only the one review that was still waiting, after its job budget was raised by one. During the work the lead first called Run C's second continuation its last, then allowed the same number as in Run A.
- **A against B is inconclusive.** Neither was accepted, it is one pair, B ran second, and the brief asks for a step order that one worker cannot show.
- **The merged harness is a third version.** `jarvis/worker.py` and `config/runner.json` changed after `f09c222`: cleaner handling of ended processes, a pause when the isolation check runs out of time, and protected licence files. No real worker job has run on it. It has tests only.
- **Two harness versions in the runs.** The first 13 jobs of Run A used `491ce1a`. The rest of A and all of B, C and D used `f09c222`, which an independent reviewer had approved. Prompts, skills, model and effort were the same. What changed is the job budget, the reading of the allowance and the handling of interrupted work, so job counts of Run A's first part do not compare with the others.
- **Same provider.** Maker and checker are separate sessions with separate credentials of one provider and may share blind spots.
- **No savings claim.** Nothing here shows that several steps, skills or free models save anything.

## Lanes of the original package
| Lane | State | Evidence |
|---|---|---|
| A. Baseline | done | `workstation-preflight.json`, `verification-workstation.json` |
| B. Skills | done for Codex workers and the lead; Hermes runs no model here, so it cannot use a skill itself | receipts in each export; `tests/test_skills.py` |
| B. TokenEconomizer, SkillOpt | tried on fixed examples without model calls; neither adopted | `experiments/`, [decisions](../../docs/DECISIONS.md) |
| C. Three objectives | two accepted, one not | this table |
| C. Comparison with one worker | run, inconclusive | `pilots.json` |
| D. Claude Code worker, outside monitor, restore elsewhere, separate OS users | not done; needs a login or a server | [runbooks](../../docs/RUNBOOKS.md) |
Each of B01 to B26 is in the [ledger](../../docs/VERIFICATION_LEDGER.md).

## Checks the reviewer asked for
| Point | Finding |
|---|---|
| Skills of uncertain origin | The eight WP originals are gone from the tree; labelled equivalents replace them. Older commits still contain them, by the owner's decision, so this is squash merged |
| Notices for adapted Apache-2.0 skills | `THIRD_PARTY_NOTICES.md` and the notices in the files |
| The updated authorisation policy at run time | Table "What enforces it" in [AUTHORIZATION](../../docs/AUTHORIZATION.md), with the test for each rule and a list of what no code enforces |
| Skills really used | Every skill offered was opened, in all 88 receipts. Opened means the session printed at least 80% of it. Whether it helped is not known |
| Usage | 97 jobs, 4.9 hours of worker time, 41.2M input tokens of which 39.0M cached, 198k output. One killed job has unknown usage. Included subscription use only |
| Recovery and continuity | Killed runner: no lost, invented or duplicated work. Computer restart: all tasks and records kept, runtime started by hand. The work passed between two lead sessions from Git and native state |
| Free-model delegation | Two small tasks on project records, both needed correction. Never in a controlled run. Saving not measured |
| CodeQL | One syntax warning on our own broken example file, kept on purpose. No open finding on `main` when read |
| Server | Not ready to buy. Conditions and their state are in [ROADMAP](../../docs/ROADMAP.md) |

## Known defects left open
See "Proposed for the next objective" in [MIRROR](../../docs/MIRROR.md): two separate text filters, no threshold for rare findings, a blocked step starts again from scratch, `triage` shown as "waiting", no automatic start of the runtime.

## Rollback
Revert the squash commit. The runtime's tables are unchanged, and the accepted modules are not used by any other code.
