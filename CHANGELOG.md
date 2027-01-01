# Changelog

## 1.1.0-rc.1 — unreleased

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
