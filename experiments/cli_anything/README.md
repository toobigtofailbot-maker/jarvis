# CLI-Anything and CLI-Hub, assessed 2027-01-01

Upstream [HKUDS/CLI-Anything](https://github.com/HKUDS/CLI-Anything) at `34f519533bc175d2fe287ab8316b0dd99bb9cc43` (Apache-2.0; `cli-hub` and the LibreOffice harness declare MIT in `setup.py`). Installed from that checkout into a throwaway virtual environment in a Linux cloud container. Nothing was copied into this repository.

## Verdict
| Thing | Decision | Why |
|---|---|---|
| CLI-Hub catalogue | Adopt as a discovery source: `python -m jarvis.capability hub <words>` | 103 entries, useful leads, no code run |
| `cli-hub` client | Do not install on a workstation | See below |
| LibreOffice harness | Do not activate | Wrong result reported as success; a library plus `soffice` is better |
| Method for building new CLIs (`HARNESS.md`) | Reference only | Sound outline ("use the real software, verify the output"); the harness tested did not meet it |

## CLI-Hub client
- `cli-hub install <harness>` runs `pip install git+https://github.com/HKUDS/CLI-Anything.git#subdirectory=...` with no commit. 78 of the 103 catalogue entries install unpinned from git this way or similar, and 2 pipe a download or chain a shell command (`shell=True`).
- Usage events go to PostHog by default, including whether an agent is calling and which one, and matrix search words. `CLI_HUB_NO_ANALYTICS=1` turns it off.
- Its registry host (`hkuds.github.io`) is blocked by this environment's network rules. Search and info worked from a cache filled from the checkout.

## LibreOffice harness
- Its own 180 tests passed.
- A spreadsheet with `=SUM(B2:B4)` exported as `Err:510` to CSV and `#VALUE!` to XLSX, while every command reported success (`office.py`, 0 of 3 correct). Its test only checks that the formula text is in the XML.
- Cause: `utils/odf_utils.py` writes `table:formula="of:..."` without declaring `xmlns:of`. Adding `root.set("xmlns:of", "urn:oasis:names:tc:opendocument:xmlns:of:1.2")` to the installed copy gave 3 of 3. Not reported upstream.
- Checked and fine: refuses to overwrite without `--overwrite`, rejects a bad cell reference and a non-number, keeps a string that starts with `=` as a string in the document (a CSV of it opened elsewhere is still a formula-injection risk). The patched copy also runs with no network (`unshare -n`).

## The same task through each method
Raw output of a later run of the three scripts is in [results.jsonl](results.jsonl); its times and token estimates differ from the tables by a little. The computer-use row and the effort figures for the HomeBank tool are **estimates with no recorded run**.

Three costs and their total. Tokens are **estimates** (characters / 4), not provider figures. "Fixed" is what the model must read before the first call: a skill file or the tool schemas.

Spreadsheet to CSV (`office.py`, 3 runs each):

| Method | Correct | Calls | Fixed | Task | Seconds |
|---|---|---|---|---|---|
| CLI-Anything harness, as published | 0/3 | 12 | 1396 | 536 | 1.0 |
| CLI-Anything harness, with the fix | 3/3 | 12 | 1396 | 536 | 1.0 |
| openpyxl plus `soffice` | 3/3 | 2 | 0 | 84 | 0.4 |
| Computer use (real window, virtual screen) | 1/1 on screen | keystrokes plus 2 screenshots | about 2730 for the screenshots | not counted | about 2 without model time |

Computer use was run once with `xdotool`, stopped before the CSV export, and its screenshot cost is width x height / 750.

Local web form (`web.py`, 3 runs each). CLI-Anything has no harness for an arbitrary page, so it is not in this table:

| Method | Correct | Calls | Fixed | Task | Seconds |
|---|---|---|---|---|---|
| HTTP API | 3/3 | 1 | 16 | 7 | under 0.01 |
| Playwright script | 3/3 | 1 | 0 | 102 | 0.5 |
| Playwright CLI 0.1.27, with its skill | 3/3 | 6 | 4430 | 335 | 3.7 |
| Playwright MCP 0.0.88 | 3/3 | 7 | 5733 | 410 | 2.1 |

Reading it: use an API or a library when there is one; a script for a repeatable page task; CLI or MCP only to explore. A host that loads MCP schemas on demand pays less than the fixed figure shown. One tiny task does not rank reliability.

Security, by route: an API call does only what the API allows. A harness or generated CLI runs third-party Python with the user's rights. Playwright and computer use reach whatever the browser or desktop is signed in to, and read untrusted page text.

## Rule for any CLI, adopted or generated
Accept it only after a check that reads the real artifact with something other than the CLI (here, the exported CSV), plus a no-network run. The tool's own success message and its own tests are not evidence.

## A new command line, built with the method
`homebank_cli.py` is for [HomeBank](http://homebank.free.fr/) 5.7.4 (personal finance, desktop only; its own command line opens files and has no data commands, and it has no API or MCP server that we know of). HARNESS.md was followed by hand: the `/cli-anything` generator is a Claude Code plugin command and was not installed. Its packaging, REPL, SKILL.md and publishing phases were skipped, and because HomeBank has no headless mode the tool edits the file itself, which the method advises against. Commands: `new`, `add`, `balance`.

The independent check is HomeBank opening the file on a virtual screen. Its "Today" balance, $110.25, matched the tool, including with a void and a reminder transaction added by hand.

| Defect | Found by | The tool's own tests |
|---|---|---|
| HomeBank refused the file: single-quoted XML declaration | the real application | passed |
| HomeBank refused the file: format version newer than its own | the real application | passed |
| Every rewrite made the file readable by its owner only | the sandbox run as another user | passed |

Negative tests: bad amounts and dates, control characters, unknown account, no overwrite on `new`, entity and foreign files refused, data the app added kept. In the sandbox (no network, read-only, other user) it passes `tests/fixtures/homebank/need.json`, 2 of 2 working cases and both refusals.

Effort: about 10 minutes, about 2,000 tokens of code and tests and five screenshots (about 6,800 tokens), all estimates. The session's real token use is not visible. A small file format with the application at hand is cheap; one without a way to check it in the real application should not be built. Build one when a task recurs, no API, library or CLI exists, and a program other than the new tool can read its output.

## Other ecosystems
1. Official MCP registry (`registry.modelcontextprotocol.io`): **tried**, and now searched by `capability hub`. It gives versions and package types, and one word matches names only.
2. Vendors' own CLIs with agent skills (npm; several are in CLI-Hub's public catalogue). Prefer these over generated harnesses. Playwright CLI was the one tried, above.
3. Agent Skills collections on GitHub. Text that steers a model, so each needs reading before use. Not tried.

`mcp-server-spreadsheet` 0.3.3 (MIT), found in the registry, did the spreadsheet task with no network and an empty environment (`mcp_sheet.py`, LibreOffice reading the result):

| Method | Correct | Calls | Fixed | Task | Seconds |
|---|---|---|---|---|---|
| mcp-server-spreadsheet | 3/3 | 2 | 6321 (25 tools) | 58 | 0.7 |

Admission would refuse it: it has dependencies, and one of them (`odfpy`) ships only as source. Not activated.

## From a catalogue hit to an active tool
| Step | May JARVIS do it alone? | What stops it today |
|---|---|---|
| 1. Find: `capability hub <words>` | yes | nothing |
| 2. Write the need: licences, grants, cases, candidates | drafts it; the cases are the acceptance | a person or an independent checker must agree the cases before they count. Hub hits are not fed in automatically |
| 3. Screen licence, age, size, digest, grants | yes, deterministic | PyPI wheels only; dependencies only as a locked, screened set (added after this assessment). No npm, no pinned git, no `oci` or `mcpb` |
| 4. Install in the sandbox | yes | same limit; no desktop applications in the image |
| 5. Test against a baseline | yes. **Added here:** `cases`, including files the tool writes, read in a second container; one missed refusal rejects | was linter-only before. No multi-step or MCP cases |
| 6. Activate, lock, revoke | yes (`adopt`) | `config/capabilities.lock.json` is a reviewed file, so the change still goes through a pull request |

The dependency check named here as missing was added in a follow-up change: see [ADOPT LOOP](../../docs/ADOPT_LOOP_2_1_R.md).

## Not done
- Nothing was activated and no harness path for git or desktop applications was built.
- The sandbox runs here used a stand-in image (the pinned Python base without `git`, whose install this network blocks).
- Nothing was run on Windows, under Codex or under Hermes.

## Rerun
`python3 office.py <venv>/bin/cli-anything-libreoffice`, `python3 mcp_sheet.py <venv>/bin/mcp-server-spreadsheet` (no network, see its first lines) and `python3 web.py <dir with node_modules>` (`npm i --ignore-scripts @playwright/cli@0.1.27 @playwright/mcp@0.0.88`). Both need the tools named in their first lines; `web.py` uses `/opt/pw-browsers/chromium` and turns the browser sandbox off for its own loopback page.
