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

## Other ecosystems, short list
1. Playwright CLI: tried above. Cheaper than Playwright MCP here, far dearer than a script. Not adopted.
2. Vendors' own CLIs with agent skills (the catalogue lists several, installed by npm): prefer these over generated harnesses. Not tried.
3. The official MCP registry as a second discovery source. Not tried.

## Not done
- No harness can be activated: admission accepts only a dependency-free PyPI wheel in the sandbox image. A git subdirectory with dependencies and a desktop application needs a pinned-commit install path and a per-application image, which should wait for a harness that beats a library.
- No new CLI was generated.
- Nothing was run on Windows, under Codex or under Hermes.

## Rerun
`python3 office.py <venv>/bin/cli-anything-libreoffice` and `python3 web.py <dir with node_modules>` (`npm i --ignore-scripts @playwright/cli@0.1.27 @playwright/mcp@0.0.88`). Both need the tools named in their first lines; `web.py` uses `/opt/pw-browsers/chromium` and turns the browser sandbox off for its own loopback page.
