# Changelog

## 1.0.0 — 2027-01-01

First standalone distribution. The release tag is `v1.0.0`. Fresh game projects use the existing `game-dev/v4` workspace schema. Earlier local installations may have other layouts.

- Ship the reusable game development package, a generator for new projects, six project roles, a bilingual reader, task verification and private preferences.
- Track scoped decisions and independent implementation reviews. Require all four review lists and block acceptance when deviations or owner questions remain.
- Include a read-only comparison for installed project files, migration guidance and local regression tests.

Existing game projects keep their own records and tools. See [MIGRATION.md](MIGRATION.md) before adopting changes.
