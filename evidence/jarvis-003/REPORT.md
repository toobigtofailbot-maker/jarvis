# JARVIS-003: what was shown, and what was not
2027-01-01. The exact head, hosted checks and the final review are named in the pull request, because a file cannot name its own commit.

## Result
JARVIS now has a private memory that its workers are given in small, permitted parts, and it used that memory to improve itself twice: a confirmed fault became an objective, was planned, repaired, reviewed twice and accepted by real workers. The first needed no manual step in between, the second one; see "Limits".

| Question | Result | Evidence |
|---|---|---|
| Does memory find the right record? | For 66% of 58 questions, against 17% with the ten newest lessons as before. Plain word overlap does as well, embeddings 74% with a quarter more text; neither difference is reliable at this size | [retrieval.json](retrieval.json) |
| Can a fresh session find its way? | Codex: all six answers right before and after; input tokens 102k before, 51k after on average, two runs each, on `71cf3bb` | [walk.json](walk.json) |
| The same with Claude? | All six right on both sides, no saving shown, one run each and not fully blind | [walk-claude.json](walk-claude.json) |
| Does knowledge survive a new process and a restart? | Lessons of the first improvement reached the workers of the second, after the gateway was rebuilt and restarted | [continuity.json](continuity.json) |
| Do reviewers block the right things? | 72 reviews of frozen commits. Real faults rejected 8 of 8 (old wording 6), commits with only rare faults 1 of 8 (old wording 0) | [review-rule.json](review-rule.json) |
| Does it improve itself? | Two of two confirmed faults repaired and accepted by real workers. The first without any manual step: 2 tasks, 4 jobs, 519k input tokens of which 453k cached. The second after one release by the lead: 2 tasks, 6 jobs, 2.3M input tokens of which 2.1M cached | [improvement-1](improvement-1/objective.json), [improvement-2](improvement-2/objective.json) |
| Are projects kept apart? | Reading, searching and changing refused to another project, private records refused to workers, in native tests. The one private record in the real runs reached no worker | class `Memory` in `tests/native/test_native.py`, [continuity.json](continuity.json) |
| Would TokenEconomizer or SkillOpt have helped? | The loop guard stayed silent on 102 good jobs, so it would have saved nothing. SkillOpt's gate agrees with the review rule that was chosen. Neither is installed | [optimisers.json](optimisers.json) |

Contract and memory together took 585 to 834 tokens per real step.

## The five layers
| Layer of ICM | Here |
|---|---|
| 0 identity | [AGENTS.md](../../AGENTS.md), 35 lines |
| 1 routing | [CONTEXT.md](../../CONTEXT.md) and one per folder |
| 2 contracts | `context/<project>/<stage>/CONTEXT.md`, without which a step does not run |
| 3 reference | documents, skills, and memory records chosen per question |
| 4 working material | the Hermes task, its worktree and job folder |

Deviations from the method are explained where they occur, as it asks.

## Skills and tools really used
| Skill or tool | By | Used for |
|---|---|---|
| icm-architect | lead | restructuring, contracts, walk test, its link checker in `_tools/links.py` |
| Spec-Kit specify, plan, tasks | lead | [objectives/jarvis-003](../../objectives/jarvis-003/spec.md). This repository has no Spec-Kit installation, so the templates were filled in by hand, and after the work had begun |
| ponytail, ponytail-review | lead | building; five faults found and repaired |
| ponytail, plan-dependent-steps, review-exact-head, ponytail-review | Codex workers | opened in every job that offered them: [receipts](improvement-1/skill-receipts.json) |
| Context7 | lead | documentation of SQLite FTS5 and Hermes |
| SkillOpt, TokenEconomizer | lead | run offline on our own results |
| FreeLLMAPI | nobody | its verified integration was merged only after this work was done; see [FREE_MODELS](../../docs/FREE_MODELS.md) |

## Independent review
A fresh reviewer, who got the objective and the diff but no reasoning, reviewed three times. First: five faults that had to be fixed and eight smaller ones, most of them reproduced by attack scripts. Second: eleven closed, one gap in deletion left, four smaller points. All were repaired. Third: accepted, with six smaller points that were then repaired or written down. The result for the last commits is in the pull request.

## Limits
- **Second improvement.** The computer was busy with other work, so the project's tests ran into their limit of 300 seconds and a sound change was sent back. The worker rightly found nothing to repair, and the step was blocked. The lead raised the limit to 900 seconds, let such a commit be checked again as it is, and released the step; the same commit was then accepted. Because the harness was repaired meanwhile, this does not count toward "two in a row" in the [roadmap](../../docs/ROADMAP.md).
- **Small numbers.** Two runs per side in the walk, 59 records, six frozen commits, two small improvements. The test questions were run twice, with 5 and then 10 records.
- **Review is not repeatable on rare faults.** Every wording rejected the two commits that JARVIS-002 had accepted, in 24 of 24 reviews. Most named the same two real faults, which became the two improvements.
- **One provider.** Maker and checker are Codex. Claude took part as lead, reviewer and in one walk. The standalone Claude Code command line is not signed in.
- **No real second project.** Release between projects is tested, not used. The `sandbox` project is a fixture.
- **Erasure has edges.** Backups, worker logs, review receipts and the text of Hermes' tasks are not reached; see [OPERATIONS](../../docs/OPERATIONS.md).
- **Windows file locks** (proposal 6 of JARVIS-002) were not reproduced in 60 trials; the added wait is a precaution.
- **The workstation's own runtime** was not touched. It gets memory when it is rebuilt after the merge.

## Rollback
Back up first. Revert the squash commit, rebuild the images and restore the backup into an empty state: old lessons are moved into memory at the first start, so the earlier version would not find them in its table.
