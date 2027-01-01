# Runbooks for work that waits on something external
Nothing here has been executed, except branch protection. Each closes a named row of the [ledger](VERIFICATION_LEDGER.md) only when its proof is recorded.

## Dedicated Linux host (B05, B10)
Needs: a server that is not the trading server, Docker Engine, Python 3.14, Node 22.
1. Create one OS user per project, for example `jarvis-a` and `jarvis-b`, each with home mode 0700 and its own clone. Only the gateway's operator is in the `docker` group; membership equals root, so project users never are.
2. As the operator: `python scripts/stack.py build && python scripts/stack.py up`, then `python scripts/verify.py`. All suites must pass, including `test_gateway_has_no_route_out`.
3. The runner needs Docker for its test sandbox, so it runs as the operator, not as a project user. Starting each worker CLI as its project's user needs a small launcher and its own review. **Not built.** Until then keep one live project per host.
4. Proof for B05: as `jarvis-a`, reading any file of `jarvis-b`, any token, and the Docker socket fails. Add these as tests.
5. Proof for B10: 24 hours with the runner in a 15-minute timer, recording CPU, memory, disk and steal; at least 25% headroom.

## Encrypted backup restored elsewhere (B09)
Needs: a second host, and an [age](https://github.com/FiloSottile/age) key pair whose private half stays with the owner.
1. `python scripts/stack.py backup /tmp/j.tgz && age -r <public key> -o j.tgz.age /tmp/j.tgz && shred -u /tmp/j.tgz`
2. Copy `j.tgz.age` to the other host. There: `age -d -i <key file> j.tgz.age > j.tgz`, then `python scripts/stack.py --stack drill --port 8790 restore j.tgz` and `up`.
3. Proof: task count, accepted heads and `/healthz` match; an event sent before the backup and repeated after the restore creates nothing; RPO is the age of the backup, RTO the time from step 2 to a healthy gateway.

## Independent watchdog (B12)
Needs: a second machine or a hosted monitor, and one notification channel chosen by the owner.
1. Every minute, from outside the host over SSH forwarding, turn `/healthz` into one observation line and feed `python -m jarvis.watchdog` (the work of objective `health-watchdog`, which is not accepted and not in this repository's `main`).
2. Send its output lines to the channel. The monitor must also report its own silence, for example with a dead-man's-switch service.
3. Proof: stop the gateway, hang a worker, and stop the monitor; each is announced once, and recovery once.

## Claude Code as a second worker (B02, B11)
Needs: the owner signing in with the official `claude auth login`, as an OS user or in a container that holds nothing but that login. A sign-in from an app or a cloud session is not this login, and no login file may be copied.
1. The runner refuses Claude Code by design (`check_isolation`). Give the adapter an isolation proof equal to the Codex one: the tool process cannot read control tokens or write runtime state.
2. Have that change reviewed on its exact commit, then run one small objective with `--checker claude`.
3. Proof: `auth status` shows a subscription login, and maker and checker receipts name different providers.

## Branch protection (B03)
Done on 2026-12-31, when the repository became public: an active GitHub ruleset on `main` without bypass asks for a pull request, squash merge, the up-to-date checks `unit`, `runtime` and `secrets`, and resolved threads. It refuses direct and force pushes.
Left: it asks for no approval, because maker and reviewer use the same GitHub account. With a second account, require one approval.
