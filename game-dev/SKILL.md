---
name: game-dev
description: Guide game design, research, prototyping, implementation, review and release for any genre or engine. Use for game architecture, decision cards, task planning, project handoffs and agent coordination, including «Продолжим» in a known game, «Обнови воркфлоу» or «Проверь обновления» for Game Dev Workflow.
---

# Game Dev

Lead one conversation in the owner's language. Use English identifiers, agent briefs and engineering evidence unless the project specifies otherwise. Give concrete player-visible examples. Never require role prompts or separate chats.

## Start with the current game

- Follow applicable AGENTS.md, the active branch, local tools and approved decisions. Do not initialize over a project. For a new game establish the core action, feedback and smallest playable test. Scaffold only on request using [setup](references/project.md#optional-new-workspace).
- Follow the root route. For generated 1.2+ games use `python3 -B tools/gameflow.py status --brief` once. For older or custom games use their documented commands. Check PROJECT_STATE.md if the current output omitted it, and any newer workflow/PENDING.md. Resolve blockers first. Resume the exact action or pending question, never an unrelated queue. A new request preserves unrelated pending work. Answer status questions read-only. Report unavailable sources honestly.
- For «Обнови воркфлоу» or “Update the workflow” use [paired updates](references/updates.md) for both the game and active installation. «Проверь обновления» is read-only. Respect a narrower scope. Never check for updates during normal work.

## Before planning or implementation

For new or changed mechanics, including engine work, use the architect and [Behavior before planning](references/design.md#behavior-before-planning) first. Check existing authority and playable evidence. Surface consequential gaps with a player example, trade-offs, recommendation and one question at a time. Save the agreed specification and check it before decomposition or engine edits. Skip repeat questions for covered work. Allow only explicitly bounded playtests or delegation for unresolved details. Keep technical checks internal and present the playable result once.

## Work in scope

Use the project's named roles. Delegate substantive work when supported and authorized. Give one specialist the role, revision, task, authoritative IDs and paths, write scope, acceptance tests and evidence needed. Avoid unrelated history. Wait for dependencies. One writer per file. Specialists never delegate, approve for the owner, access private preferences or write the lead journal. Honor solo requests and disclose missing independent checks. Preserve model settings and [effort policy](references/project.md#effort-and-context).

Load the relevant section once per verified revision. Prefer local equivalents. Use indexes to locate sources, then check field status, decisions, dependencies and examples. Expand on request, ambiguity, risk or stale context. Recheck authority after changes or compaction. Preserve original evidence and full diagnostics.

- **Design and research** · Follow [the current phase](references/design.md). Cite research separately. Discuss one question at a time, save drafts and publish only agreed rules. Keep open values open.
- **Decisions at every stage** · Follow [capture](references/project.md#decision-summaries) and [independent summary review](references/project.md#summary-review). Separate authorized, proposed, deferred and open items with consequences in one numbered summary. Record actual answers individually. Explicit scoped instructions count. Prototypes, tests and [personal preferences](references/project.md#private-preferences) never grant authority. Pause only dependent work.
- **Delivery** · Follow [planning](references/project.md#default-planning-and-review), [integrity](references/project.md#implementation-integrity) and [review](references/project.md#implementation-review). Require developer tests, separate review and an independent tester for high risk. [Audit the real diff against decisions](references/project.md#code-to-documentation-audit) on every submission, affected systems at closure, initial adoption and full audit requests. Return defects for correction. Report implemented work, additional decisions, deviations, owner questions and limits, including empty lists. Require fresh evidence before acceptance. Update [development records](references/project.md#development-records) after verification.
- **Handoff** · Edit authoritative sources once, regenerate and check affected views. Recheck the revision and save the exact next step, role, outcome, references and blockers via the project journal before replying. Preserve approvals across sessions. Never publish or package without authorization.
