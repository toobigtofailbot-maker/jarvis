# Third-party notices
Some skill files in this repository are copies of other people's work. Each stays under its own license, listed here; nothing in this repository relicenses it. The recovered copies are under `skills/originals/`, in `claude-code/` and `codex/`.

| Work | Copyright | License | Source and revision | Copies here |
|---|---|---|---|---|
| ponytail, ponytail-help | 2026 DietrichGebert | [MIT](licenses/ponytail-MIT.txt) | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) `84740e3d344b69b4a133201fa519eb37a62a2b2a` | `claude-code/`; ponytail also in `.claude/skills/` and `.agents/skills/` |
| ponytail-review | 2026 DietrichGebert | [MIT](licenses/ponytail-MIT.txt) | same, `79c099b752c86096126b7a7105cf756458d4c535` | `claude-code/`, `.claude/skills/`, `.agents/skills/` |
| ponytail-audit | 2026 DietrichGebert | [MIT](licenses/ponytail-MIT.txt) | same, `c01848810e995f356b91dfcf5d1d24fa8c5dda67` | `claude-code/` |
| ponytail-debt | 2026 DietrichGebert | [MIT](licenses/ponytail-MIT.txt) | same, `30d6b898ae74d4361da346a2bdefd71c67692e3f` | `claude-code/` |
| ponytail-gain | 2026 DietrichGebert | [MIT](licenses/ponytail-MIT.txt) | same, `4b7c7b9028a008c987dbd88ac8241b35e482cadc` | `claude-code/` |
| systematic-debugging, verification-before-completion | 2025 Jesse Vincent | [MIT](licenses/superpowers-MIT.txt) | [obra/superpowers](https://github.com/obra/superpowers) `bb92a77741419a4ab5f06e711a283343f1ada0c3` | both hosts |
| code-simplifier, prompt-optimizer | 2025 Functional Software, Inc. dba Sentry | [Apache-2.0](licenses/sentry-skills-Apache-2.0.txt) | [getsentry/skills](https://github.com/getsentry/skills) `d18b7aa8ba878354e5c348310230e652f7690f9c` | both hosts |
| post-patch-validation, by Scott Arciszewski | Trail of Bits | [CC BY-SA 4.0](licenses/trailofbits-skills-CC-BY-SA-4.0.txt) | [trailofbits/skills](https://github.com/trailofbits/skills) `442fc9d6c89b1e937e6f7a477e7071ea75fcbea4` | both hosts |
| speckit-specify, speckit-plan, speckit-tasks | GitHub, Inc. | MIT, `LICENSE` in each folder | [github/spec-kit](https://github.com/github/spec-kit) `902ee5facce8791560e8e5a5eafbe9dee37cd2ea` | both hosts |
| icm-architect | 2026 Jake Van Clief | MIT, `LICENSE` in each folder | [RinDig/icm-architect](https://github.com/RinDig/icm-architect) `8bc2f5610d3843b3ffa31a142effe6b6337fef3c` | both hosts; `scripts/links.py` also as `_tools/links.py`, unchanged, license in `skills/originals/claude-code/icm-architect/LICENSE`. The `CONTEXT.md` files and templates under `context/` follow its method |

## Changes made to the copies
- `codex/` copies of code-simplifier, prompt-optimizer, post-patch-validation, systematic-debugging and verification-before-completion: `SKILL.md` was modified by adding a "Codex installation compatibility boundary" section. The modified post-patch-validation is an adaptation and is itself offered under CC BY-SA 4.0.
- spec-kit: both hosts' `SKILL.md` files, and the `UPSTREAM_SKILL.md` files in `codex/`, were rendered from the upstream command templates; the `codex/` ones also add a "Codex compatibility" section.
- `PROVENANCE.json` and `UPSTREAM-LICENSE` files were added next to some copies.
- The remaining files match their upstream revision, apart from line endings.

## Not covered by the project license
The Apache-2.0 [LICENSE](LICENSE) applies to project-owned material only. It does not apply to:
- the third-party works listed above, including their modified copies;
- recovered helper skills of unproven authorship that appear in earlier commits on the JARVIS-002 branches. No license is granted for them.

## Used but not copied
Hermes Agent, SQLite, Python packages, Ruff and the Codex CLI are downloaded at build or install time from the pinned locations in `infra/`, `config/capabilities.lock.json`, `tools/workers/` and `tools/discovery/`, under their own licenses. This repository does not redistribute them. Anyone who publishes a built image does, and must then carry those licenses too.
