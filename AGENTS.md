# Maintaining Game Dev Workflow

Work on the reusable workflow here. Keep individual games, engine projects, credentials, personal preferences, conversation exports and user-specific paths outside this repository.

- Read VERSION, CHANGELOG.md and the relevant source before editing. The maintained package lives in game-dev/. Its generator embeds the project entry instructions and role definitions.
- Keep agent-facing instructions and tests in English. Use Russian in the user guide and the user's language in conversation. Preserve bilingual reader content.
- Exercise changes in temporary game projects. Run python3 -B -m unittest discover -s tests -v from this root. Never initialize a game in this checkout or overwrite an existing game.
- For a release, update VERSION, CHANGELOG.md and the migration notes together. Keep the release number separate from the game workspace schema. Explain compatibility, tests and rollback. Tag only a verified release that the maintainer authorized.
- Review staged paths for private content. Do not publish, invite users or change repository visibility without authorization.
