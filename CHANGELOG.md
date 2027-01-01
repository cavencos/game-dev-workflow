# Changelog

## 1.3.0 — 2027-01-01

- Use the existing architect to review player behavior before decomposition and implementation. Discuss missing choices one at a time and preserve explicit approvals. Present one playable outcome after independent technical checks.
- Add a read-only `behavior ID` check, verified decision links, scoped playtests and delegation. Bind the behavior record to task and stage snapshots. Keep missing or unresolved work out of active briefs.
- Retain v5 history and previously sealed evidence. Update the inventory and review policy together with the local adapter. See [migration and rollback](MIGRATION.md#from-120-to-130).

## 1.2.0 — 2027-01-01

- Use scoped references and short role assignments. Keep source records, owner authority and independent checks intact.
- Add opt-in `status --brief`, `build --brief`, `check --brief` and paginated CSV `find QUERY --index` to the generator. Preserve detailed output, verification, blockers and warning paths.
- Include a local test runner with complete logs, offline size tests and a calibrated release check. See [migration and rollback](MIGRATION.md). Schema v5 and shared module identities remain unchanged.

## 1.1.3 — 2027-01-01

- One explicit workflow update covers the active game and the active game-dev installation. Check each independently against one stable release. A check-only request and a repeated current update make no changes.
- Add read-only `compare.py GAME --shared --skill INSTALL_DIR` and standalone `--skill INSTALL_DIR`. Compare the complete package, including supporting scripts and references. Keep personal paths out of shared records.
- Include the same update instructions in the skill and generated workspaces. Keep v5 data and current shared modules unchanged. See [migration and rollback](MIGRATION.md).

## 1.1.2 — 2027-01-01

- Bind independent stage reviews to the decision receipts, approved definitions, task plans, implementation and evidence seen by the reviewer. Reject stale snapshots at review, before taking a new response and at closure. Keep progress-only notes neutral and replay past approvals against their original evidence.
- Preserve saved answers through an open checkpoint. Refresh a stale pending review without deleting the first report. An unresolved gap still requires a replacement batch.
- Generate Git attributes for new workspaces without an existing policy. Keep unknown and extensionless inputs byte-exact across checkouts. Normalize recognized text to LF. Preserve existing project rules and LFS filters.
- Cover both changes with CLI regressions and a real Git clone using Windows checkout settings. V5 history and inventory identities stay intact. See [migration and rollback](MIGRATION.md).

## 1.1.1 — 2027-01-01

- Include unfamiliar and extensionless inputs by default. Share the scanner with engine adapters. Preserve authored nested build inputs, skip declared private and generated outputs and fingerprint unknown formats byte for byte.
- Require the exact reviewed scope, a declared test for each effect and a decision link or internal explanation. Bind the report and implementation fingerprints to the independent review before sealing. Reject changes made between review and acceptance.
- Bind responses, including unanswered choices, and approved definitions to the journal. Check linked large-task scope again before capture. Block stage completion with pending decisions, unapproved scope or incomplete work.
- Add an offline shared-module manifest, `compare.py GAME --shared` and an explicit, two-step upgrade for verified 1.1.0 workspaces. Keep schema v5 and earlier evidence. Follow [MIGRATION.md](MIGRATION.md) before updating. Roll back the tools and metadata together.

## 1.1.0 — 2027-01-01

- Verify actual implementation files and the entire review report against the accepted task. Preserve every reviewed change in order, even when a later task edits the same file. A rebuild cannot replace the original evidence.
- Add read-only `changes` and `changes TASK_ID`. Detect unassigned additions, edits and removals. Check both the recorded verdict and the report contents, including edits that preserve the revision and snapshot.
- Separate ongoing work from final acceptance. The planner records the review seal after independent review. Historical work keeps its evidence without authorizing future tasks. The inventory handles common engine inputs, cross-platform text line endings and binary Git LFS identities.
- Provide a two-step baseline import for previously verified v5 workspaces. Keep older and custom workspaces on their own tools until their owner authorizes a tested migration.

- Capture ordered decisions, partial answers and review evidence before closing a checkpoint. Preserve decisions superseded by recorded replacements. Expose history on demand.
- Require independent checks on large and stage-end summaries. Allow a one-off check or persistent review of every summary on request.
- Tie implementation reviews to observed effects and approved scope. Route clear defects back to development and escalate new choices.
- Retain empty catalog directories on a fresh clone. Compare workspace formats and flag older or custom projects without editing them.
- New workspaces use `game-dev/v5`. Existing projects require the [adoption guide](MIGRATION.md). Keep the original validator, journal and rollback point until the project-specific changes pass validation on a copy.
- Run `python3 -B -m unittest discover -s tests -v` before integration. No automatic migration or publication.

## 1.0.0 — 2027-01-01

First standalone distribution. The release tag is `v1.0.0`. Fresh game projects use the existing `game-dev/v4` workspace schema. Earlier local installations may have other layouts.

- Ship the reusable game development package, a generator for new projects, six project roles, a bilingual reader, task verification and private preferences.
- Track scoped decisions and independent implementation reviews. Require all four review lists and block acceptance when deviations or owner questions remain.
- Include a read-only comparison for installed project files, migration guidance and local regression tests.

Existing game projects keep their own records and tools. See [MIGRATION.md](MIGRATION.md) before adopting changes.
