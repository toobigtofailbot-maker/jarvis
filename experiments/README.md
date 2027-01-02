# Offline evaluations of optimisers
`python experiments/run.py` checks out each tool at an exact commit into a temporary folder and runs our fixture against it in a
container with no network, a read-only root and no access to this repository, sessions or logins. No model is called. Results go to
`evidence/jarvis-002/experiments/`. Nothing here is installed, and nothing may write a skill, a test or a policy.

# Trials of JARVIS-003
Results are in `evidence/jarvis-003/`. The first two call a real model through the signed-in Codex subscription; the others call none.

| Script | Question | Result |
|---|---|---|
| `review_rule.py` | Which wording makes a reviewer block real faults and let rare ones pass? | `review-rule.json`, first eight reviews in `review-rule-first.json` |
| `walk.py` | Can a fresh session find its way, before and after the ICM structure? | `walk.json` |
| `retrieval.py` | Does memory find the right record? | `retrieval.json`; questions beside it |
| `optimisers_real.py` | Would TokenEconomizer or SkillOpt have helped on our own past jobs? | `optimisers.json` |

# Reel intake
`reel_intake/` holds the test kit for the Instagram Messaging API trial; see its README.
