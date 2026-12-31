# Independent reviews

Each review was done by a separate agent with a fresh context, on an exact commit, with permission to attack and no permission to edit. The maker fixed the findings; the reviewer rechecked them.

| Round | Commit | Verdict |
|---|---|---|
| 1 | `c2489b0` | Changes required: 1 critical, 6 high, 12 medium |
| 2 | `0abcece` | Changes required: 2 high, 1 medium-high, 2 medium, 3 low |
| 2, recheck | `39fef66` | Approved for real Codex workers on this host, private repository, a person merges |
| 3, changes since then | `ad997f2` | Changes required: 3 medium, 2 low. No new way past a gate, nothing hidden in the worker-written report |

## Round 1
| Finding | Resolution |
|---|---|
| C1 A worktree could redirect the owner's git and run programs | Git metadata comes from the repository's own records; nested repositories and links are refused |
| H1 Protected paths bypassed by letter case or quoting | Exact names from git, compared without case, plus names protected anywhere |
| H2 Test gate could be skipped or faked | Exact export, no module shadowing, tests must report a count, deleted tests refused, original tests rerun |
| H3 Worker-written logs reached the checker as text to trust | Logs are left out, material is labelled as untrusted, gate settings are protected |
| H4 Nothing proved that workers cannot read control tokens | Checked against the real sandbox before every run; refuses otherwise |
| H5 Some failures looped forever | Every failure ends in release, block or a clear stop |
| H6 A timed-out test container kept running | Removed on every exit, with a second limit inside the container |
| M1–M4 Gateway: unfinished parents, races, order of recording | Refused, serialised, validated before recording |
| M5, M6, M12 Capabilities: manifest location, revoked items, scope | Registry holds the manifest; restore screens again; project grant checked on every use |
| M7 Connections could be exhausted | Limits in total and per source |
| M8–M11 Two runners, orphans, moving base, replayed bad plan | Lock, whole process tree contained, base fixed once, new plan each time |

## Round 2
| Finding | Resolution |
|---|---|
| N1 A repair checkout let git-lfs, run by the owner, contact an address chosen by the worker | Every git filter the owner has configured is switched off |
| N2 `jarvis/gateway/__init__.py` would replace `gateway.py` without touching it | Packages and extension modules beside a protected file are refused |
| N3 An interrupted attempt could stop every later start | Unfinished attempts have a name the scan cannot match |
| N4 A signed-out CLI or missing image blocked the whole backlog | Such problems pause the runner and release the task |
| N5 Test output could exhaust memory | Output is capped and the container stopped |
| N6 The isolation check could pass without proving anything | Files must exist, all tokens are checked, and writes to runtime state must fail too |
| N7 An interrupted adoption was never continued | It resumes |
| N8 Containers outlived a killed runner | Time limit inside the container, CPU limit |

## Round 3
| Finding | Resolution |
|---|---|
| The CPU limit became "none" when Docker did not answer | An answer below 1 or a failed call pauses the runner; tested |
| The report listed tasks waiting for the owner as in progress. Two Codex checks had missed it | Listed under "Needs you" with the reason; tested |
| Workers could edit the report, which the owner runs with the operator token | Protected |
| A missing CLI or Docker gave a crash, not a pause | Pauses |
| Wrong reason written beside the secret-scan exception | Corrected |
| Found by our own full run: with the test image missing, Docker tried to download it, and a slow network was blamed on the change | Docker never downloads that image |

Left as is: the report shows Markdown escapes in a terminal, and a rejected plan appears only as `triage`.

## Not covered by any review
Native Linux is covered by hosted tests only. A second attempt inside a worktree whose `.codex/` folder an earlier attempt altered (Codex appears to protect that folder itself).
