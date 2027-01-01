# Offline evaluations of optimisers
`python experiments/run.py` checks out each tool at an exact commit into a temporary folder and runs our fixture against it in a
container with no network, a read-only root and no access to this repository, sessions or logins. No model is called. Results go to
`evidence/jarvis-002/experiments/`. Nothing here is installed, and nothing may write a skill, a test or a policy.
