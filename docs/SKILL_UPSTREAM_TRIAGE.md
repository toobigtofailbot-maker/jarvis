# Upstream skill sources: triage of 2027-01-01

19 pinned sources were asked; 14 had moved. Each skill's folder was compared file by file between the pinned commit and the
default branch (`ponytail` c018488, `superpowers` 522986d, `vercel-labs/agent-skills` 18e8440, `vercel-labs/skills` d39719a,
`trailofbits/skills` c8b8821). Spec-Kit skills are rendered from templates, so its `templates/` were compared. **Nothing was
installed, updated or re-pinned.** A change is adopted through `docs/ADOPT_LOOP_2_1_R.md`.

## Worth adopting, in this order

| Skill | What changed | Why it matters | Before adopting |
| --- | --- | --- | --- |
| `web-design-guidelines` | 1.1.0 reads a bundled snapshot pinned by commit and SHA-256 instead of fetching rules at run time | Removes instructions pulled from the network on every use | Check the bundled file against its stated hash and source commit |
| `find-skills` | Says never to update skills without the user's confirmation | Matches this project's own rule | Read the diff |
| `speckit-analyze`, `speckit-checklist` | Analyze no longer saves a one-off feature folder to `.specify/feature.json`; checklist now requires a spec | Fixes unwanted state changes | Update the scripts with the templates; run on a sample feature |
| `systematic-debugging` | A safety example's temp-folder check no longer accepts sibling folders; a broken cross-reference | Small correctness fix | Read the diff (8 files) |

## Needs a measurement first

- `ponytail-review`: asks the reviewer to try values just below and above every limit. It changes review behaviour, so compare
  old and new on changes with a known boundary bug. The pinned commit is not on the default branch's line.
- `codeql`, `semgrep`: a few added lines in one workflow file each. Look when they are next benchmarked.

## No action

- `ponytail` (one argument hint), `ponytail-debt`, `ponytail-gain`, `ponytail-help`: wording.
- `dimensional-analysis` (rewritten) and `trailmark`: both already archived here.
- No change in the skills used here: `anthropics/skills`, `getsentry/skills` (except as below), `caveman`,
  `openai/codex` (`review-agent`), `verification-before-completion`, the other `trailofbits` skills.
- `freellmapi`, `SkillOpt`, `compound-engineering-plugin`, `vercel-react-best-practices`, `sentry-security-review`: tools or
  skills without a folder of that name upstream. Their changes were not assessed skill by skill. `freellmapi` is a running
  service pinned by image version and changes there need their own look.

## Provenance correction

Three Microsoft skills recorded `anthropics/claude-plugins-official` as their source. Their pinned commit does not exist there;
it is a commit of `MicrosoftDocs/mcp`, which the record now names. Since that commit only one reference file of
`microsoft-skill-creator` changed. The installed copies were not compared byte for byte with it.
