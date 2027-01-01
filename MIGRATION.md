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

### From 1.1.1 to 1.1.2

1. On a clean isolated copy run the existing `check`, `status` and game tests. Preserve the journal, task seals, views, implementation baseline, active handoff and any legacy metadata. Finish saving interrupted answers with the matching reader. Never rewrite a closed batch to add a new stage snapshot.
2. In a standard generated workspace update `tools/gameflow.py` and `tools/review_policy.py` from the verified release scripts. Merge the guidance in `workflow/project.md`. In `workflow/upstream.json` set `version` to `1.1.2` and set `shared.sha256["review_policy.py"]` to `fa4c18b15975ffa2a576799d16796ad06fa40648e3fcbea76d01b77fd6b72be6`. Preserve the other fields, including any earlier cutover. Verify all three modules using `python3 -B compare.py "/path/to/game" --shared` from the verified release. Do not run `init` or the 1.1.0 baseline upgrade in an existing 1.1.1 workspace. Adapters keep their own layout and apply the same live stage checks in their existing command handlers.
3. A pending stage review from 1.1.1 needs a fresh review before closure. Use the current snapshot from `status`. If an answer was already saved, record that response with `--keep-open` and review a new stage batch. Retain the original receipt. Test an intervening decision, an updated implementation and a progress-only note on disposable copies.
4. Inspect Git rules before adopting checkout changes. The generator creates defaults only when the root attributes file is absent. Generate a separate temporary reference with `init` and compare the rules. Retain local exceptions, nested rules, binary formats and LFS filters. Test a clean clone with `git clone --no-local --config core.autocrlf=true SOURCE DEST`. Inspect `changes` and run `check` there. Reconcile any difference with the original bytes. Never regenerate the baseline to clear a mismatch.
5. Run `build`, `check`, `status`, both test suites and the shared comparison again. Check the original history, exact next step and approved game inputs. Commit the coordinated tooling, metadata, documentation and any approved Git policy changes together. For rollback restore the complete previous tooling, metadata, Git policy and matching views from the verified copy. Keep subsequent work separate until its journal can be replayed by a compatible reader.

### From 1.1.0 to 1.1.1 or 1.1.2

For a generated v5 project with a verified implementation baseline, work on an isolated copy of the clean accepted revision. Run the prior validator first, preserve the original source and journal, finish pending responses and reviews and check one complete task manually. Stop on any unexplained difference. The upgrade keeps original approvals, task seals, review evidence and the implementation baseline.

1. Copy the matched `game-dev/scripts/` Python files to `tools/` on the isolated copy. Merge instructions, roles and references with local conventions. Do not initialize. Inspect any existing workflow metadata before proceeding. Custom workflows require an adapter and their own verified checkpoint.
2. Compare the inventory with the original project. Nested Markdown or text reports already bound to historical reviews keep their original hashes. Review unknown files, nested build inputs, LFS assets, text handling and exclusions. If previously untracked inputs block the upgrade, retain them in the original checkout and set them aside **only in the disposable copy**. Restore them after upgrading as authorized, separately reviewed task changes. Never drop them from the final tree. If existing tracked fingerprints or paths no longer match, keep the old validator until an adapter preserves those historical identities.
3. Run `python3 -B tools/gameflow.py upgrade`. Verify the displayed digest, old history, approved definitions, prior tasks and module fingerprints against the verified checkout. Use `upgrade --confirm DIGEST` only with that exact result. It adds `workflow/upstream.json` and a cutover reference to the journal. No old review is rewritten. An interrupted write can be resumed with the identical preview. Never remove metadata to repeat an upgrade.
4. Restore and review any set-aside inputs under the new rules before handoff. Run `build`, `check`, `status`, and the game tests. From this checkout run `python3 -B compare.py "/path/to/game" --shared`. Verify a clean clone and compare all original inputs and the next step. Commit the matching tools, metadata and journal together. For rollback restore the prior tools, metadata, generated views and journal together on the copy, then use the original validator.

For adapters, use the unmodified inventory, review policy and preferences modules. Keep project-specific paths and exclusions in the local wrapper. Map each module name to its actual relative file under `shared.paths` in `workflow/upstream.json`. Store the independently verified LF-normalized source SHA-256 values under `shared.sha256` and the selected version under `adopted.version`. Keep the full upstream commit in the project record. A shared comparison reads files without executing the project. Test the adapter separately, including unassigned inputs, invalid evidence, partial approvals and stage closure. Never copy a game's data into this distribution.

### Existing v5 games from the preview

Only use this procedure after owner approval on a verified, isolated copy that still uses the original v5 journal and has no implementation baseline. A v4 or customized project needs its own migration. Use the matching 1.1.0 tools for this preview-only procedure, then follow the 1.1.1 upgrade above. For a fresh 1.1.0 or later workspace, `init` already created the baseline. Never reset it.

1. Use the original validator first. Pin a known revision. Inspect actual game files, engine settings, tests, reports and historical tasks against the approved scope. Exclude unfinished work from the cutover. Resolve uncertain evidence with the owner. Never convert an unexplained difference into an accepted change.
2. Compare the generated instructions and merge local adaptations. Install the matched pair `game-dev/scripts/gameflow.py` and `game-dev/scripts/inventory.py` under the game's `tools/`. Compare `game-dev/references/project.md` with `workflow/project.md`. Check the inventory policy against the project tree, including exclusions and local resources. Reports can be Markdown, plain text or JSON under `reports/`. Test a clean clone so local-only files cannot become dependencies.
3. Run `python3 -B tools/gameflow.py baseline --revision REVISION` with the verified source identifier. This read-only preview lists the actual input fingerprints, hashes of completed tasks and evidence, and a digest. Check all of them. The revision is a label, so verify the checkout independently. If a prior validator or the preview fails, stop and investigate.
4. On that same verified copy run `python3 -B tools/gameflow.py baseline --revision REVISION --confirm DIGEST` using the exact preview digest. This writes `workflow/implementation.json` and adds `implementationBase` to the journal. Keep the two files in one commit. No historical review is fabricated. A changed input invalidates the preview. If interrupted after the first write, replay only with the same verified data. A completed baseline cannot be replaced with this command.
5. Run `build`, `check` and `status` with the new tool. Validate the first new submission using [Implementation integrity](game-dev/references/project.md#implementation-integrity). In a disposable copy modify an accepted source, then restore it and independently replace the review text while retaining both identifiers. Both changes must fail validation and rebuild. Check that the restored state passes, including on a second checkout.

## 3. Verify and hand off

- Run the game's own validation, build and test commands. Verify that pending work resumes at the same question and historical records remain readable.
- Check partial approvals, changes to approved content, independent tasks, missing review sections, rejected changes, unresolved deviations and pending owner questions.
- Compare a submitted change against its original tests and behavior. An edited expectation can conceal an unauthorized change even when all submitted tests pass.
- Check that private preferences stay out of shared files. Rerun the comparison and explain intentional differences. Record the source release, adopted changes, exceptions and remaining work in the game's existing checkpoint system.
- Test rollback on a disposable copy by restoring the original tools, data and views together. Run the prior validator and confirm the same checkpoint and pending items. Repeat the new checks in a clean clone before handoff.
- If verification fails, revert only the approved migration changes against the saved baseline. Keep unrelated work and report what still needs attention.

A second computer using the same game repository should synchronize the reviewed game changes and run its local checks. A different game needs its own audit.
