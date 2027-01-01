# Update the game and the active Game Dev skill

The lead owns this operation. Use this procedure only for an explicit Game Dev Workflow request. Respect a narrower scope, an exact version or a request to stop after the audit.

| Owner request in a game project | Action |
|---|---|
| Обнови воркфлоу / Update the workflow | Check and apply compatible updates to both the current game's infrastructure and the active game-dev installation. |
| Проверь обновления / Check for Game Dev Workflow updates | Inspect both targets and report. Do not edit either target, write a checkpoint or change preferences. |
| Update only the skill or only the project | Change only the named target. Report its actual status. |
| Continue, play, build, pull or start a chat | No upstream check or update. |

A direct update request authorizes the compatible work in the selected scope. Do not stop at an audit or ask for another prompt. It does not authorize publishing the game, changing global settings, accepting gameplay, overwriting local customizations, downgrading, converting the game schema or adding new access.

## Identify one release

1. Read the current game instructions, checkpoint and upstream record. Use the project's review route when provided. Keep game remotes, engine, architecture, approved decisions, history, tests, private preferences and next action intact. Inspect local changes. Never reset a working tree or run init inside a game.
2. Use the official source https://github.com/cavencos/game-dev-workflow in a separate directory. Resolve the latest stable published release, excluding drafts and prereleases, unless the owner identified a specific release. Verify the tag, full commit and VERSION together. Use the same immutable revision for both targets and the entire run. An explicitly supplied verified checkout also works offline. Do not infer the release from main or from a game's schema. Read the release notes and relevant MIGRATION.md sections. If the project has the same verified procedure, read it only once.
3. Identify the actual active installation via the client's skill listing or the instructions loaded for this game. Match the exact frontmatter name `game-dev`. Use the directory containing SKILL.md, not the distribution, the project root or a parent containing other skills. Distinguish managed account installations, per-device installs and project-local copies. Never choose between ambiguous copies, follow package links, change another user's install, or put machine paths in shared files. If the skill is absent, use the client's supported installation method in the user's scope when authorized. Never duplicate a managed installation.

## Inspect both before writing

Run these commands from the verified release. Use `py -3` on Windows if needed. Replace the paths yourself. Do not ask the owner to run commands. Use an isolated copy for any tests that generate files.

```bash
python3 -B compare.py "/path/to/game"
python3 -B compare.py "/path/to/game" --shared --skill "/path/to/active/game-dev"
```

The first command reports differences including local adapters. The second fails if either the recorded version and shared modules or any installed package file differs. For a managed installation available only by API, compare its full file inventory and contents via the supported reader and run the project check separately. A version string, a single matching file or a successful pull is insufficient. Verify local wrappers, role instructions and current handoff separately. Identify the previous release of each target independently from exact matches or recorded evidence. An unknown version stays unknown.

If a managed service replaces only `assets/icon.svg`, confirm the replacement in the provider's saved version independently of the local copy. Supply its exact SHA-256 with `--managed-icon-sha256 DIGEST` to verify the local icon. Report it as provider-managed. Never derive the expected digest from the file being checked, ignore other differences or use this option for plain installs. An unverified icon remains a reported difference.

For an audit stop here. For an update, prepare a concise plan and a reversible test copy for the work that differs. If everything matches, report both as current and finish without writes. If the game already matches, continue with the skill on this machine. A skill-only change never creates a game decision or journal entry.

## Apply the authorized changes

1. First check whether the project's own repository already carries the target infrastructure. Prefer its verified compatible version. Use a fast-forward only within the requested scope on a clean tracking branch. If that would introduce unrelated changes, integrate the authorized infrastructure separately. Never replace the game remote with the distribution.
2. For a standard game follow the release migration guide. Merge the tools, entry instructions, profiles and workflow references that changed. For a custom game port the relevant changes through its own adapter, preserve the native entry points and local tests, and keep the shared modules identical. Exercise at least one successful and one blocked case. Follow the local decision procedure for an actual project migration. Use the existing owner instruction as authority. Preserve the active milestone and exact next action.
3. Update the **whole** `game-dev/` package from the pinned release. For a managed skill use its supported update, validation and save procedure in place, keeping the skill identity and availability. For a plain installation compare with its prior release, stage a complete replacement alongside it, validate, then swap only that package with a recoverable original. Include scripts, references, assets and agent metadata. Keep unrelated files intact. Stop the affected write if local modifications cannot be reconciled or the target is ambiguous. Never store personal settings in the package.
4. Verify the actual installation after saving. Run the paired comparison again, check the project-specific tooling, and run tests appropriate to the changed targets. Test the updated generator only in a new disposable game. For 1.2+ releases run the release checks in MIGRATION.md. Preserve full logs locally, returning concise passing totals and all diagnostics. Validate generated documents and the exact handoff. Record the verified project version, full upstream commit and date in the game's own metadata for a real project upgrade. Keep existing baseline, legacy fields, approvals and receipts. Check the final tracked diff. Use the same tests on the final project. Do not publish or push the game without authorization.

If validation fails, restore only your failed changes when safe. If either target is inaccessible or still inconsistent, identify it explicitly and finish independent authorized work. Never claim both targets succeeded based on one. On retry repeat the comparison, skip verified parts and finish the other. Report the game and skill separately in the owner's language, including previous and verified versions, tests, any remaining action and whether the checkpoint changed. Other independent device installations are outside this run.
