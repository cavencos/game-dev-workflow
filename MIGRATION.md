# Adopting a workflow release in an existing game

Use this guide as the infrastructure or lead agent. Keep this repository and the game in separate directories. Fresh projects use `game-dev/v5`. This release provides a read-only preflight and a manual adoption process. There is no automatic conversion.

## 1. Audit without editing

1. Read the game's instructions, current checkpoint, pending work and local tooling. Identify the current workspace format from its own sources. Record the release tag or commit you are comparing against. Keep the game owner's instructions authoritative.
2. Run `python3 -B compare.py "/path/to/game"` from the workflow checkout. This inspects the journal marker and checkpoint links, warns about common custom entry points and compares the files normally supplied by the generator. Exit code zero means the comparison ran. It does not certify compatibility. Inspect local equivalents, especially for customized projects. A different file can be a deliberate improvement. An absent path can have an equivalent elsewhere.
3. Check one real task end to end against the [records and review guide](game-dev/references/project.md). Compare decision scope, retained approvals, dependencies, independent tests, review evidence, private preference isolation, generated views and next-session handoff. Preserve project-specific rules and local extensions.
4. Present one numbered migration plan in the owner's language. Identify what already works, missing behavior, conflicts, affected files, tests and a rollback point. If no changes are needed, stop. Wait for explicit approval of the proposed scope.

### Interpret the preflight

| Result | Next step |
|---|---|
| `SCHEMA` | The journal declares v5. Use the local validator and verify approvals and dependencies independently. |
| `LEGACY` | Retain the v4 reader and its original journal. V5 expects batch receipts, explicit progress-only checkpoints and task decision references. Replacing the script or changing the format label alone breaks existing projects. |
| `CUSTOM`, `UNKNOWN` or `INSPECT` | Identify the native sources and tools with the owner. Missing, linked, oversized, malformed or unfamiliar files need local inspection. Adapt the checks to local equivalents. |

## 2. Integrate the approved changes

Protect existing work and choose a reversible branch or baseline. Reuse local equivalents. Update only the approved instructions, profiles, tools, documentation and tests. Do not run `init` against an existing game. Keep project files and personal guidance out of this distribution.

For older schemas, preserve the current reader and validator until a compatible migration is tested. Never change just the format tag. Preserve IDs, evidence, approval history and accepted game behavior. If a past record lacks evidence, keep its historical status and identify the gap. Never manufacture a historical sign-off. Apply stricter checks to new work. Test on a copy before migrating live data.

Record a cutover revision and compare IDs, decision versions, pending items, supporting evidence and the exact next action before and after the trial. Preserve the old journal byte for byte with its matching reader. Keep unknowns open. Never backfill `noDecisions`, invented review receipts or fresh approvals for legacy rows. If the local tool cannot distinguish historical evidence from new approvals, keep it in place and port the checks prospectively in a separate branch. Verify one representative change from decision through code, tests and review. Inspect actual behavior for previously undocumented choices. Scope changes require the owner's decision.

## 3. Verify and hand off

- Run the game's own validation, build and test commands. Verify that pending work resumes at the same question and historical records remain readable.
- Check partial approvals, changes to approved content, independent tasks, missing review sections, rejected changes, unresolved deviations and pending owner questions.
- Compare a submitted change against its original tests and behavior. An edited expectation can conceal an unauthorized change even when all submitted tests pass.
- Check that private preferences stay out of shared files. Rerun the comparison and explain intentional differences. Record the source release, adopted changes, exceptions and remaining work in the game's existing checkpoint system.
- Test rollback on a disposable copy by restoring the original tools, data and views together. Run the prior validator and confirm the same checkpoint and pending items. Repeat the new checks in a clean clone before handoff.
- If verification fails, revert only the approved migration changes against the saved baseline. Keep unrelated work and report what still needs attention.

A second computer using the same game repository should synchronize the reviewed game changes and run its local checks. A different game needs its own audit.
