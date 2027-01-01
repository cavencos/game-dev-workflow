# Project setup and work cycle

[Select one workflow](#select-one-workflow) · [Optional new workspace](#optional-new-workspace) · [Decision summaries](#decision-summaries) · [Private preferences](#private-preferences) · [Default records for new projects](#default-records-for-new-projects) · [Development records](#development-records) · [Default planning and review](#default-planning-and-review) · [Implementation review](#implementation-review)

## Select one workflow

Read the current project's instructions and saved checkpoint first. Use its paths and commands whenever it has a workflow. Never move or replace a working documentation tree just to apply this skill. A design question, source check or continuation does not authorize installing scaffolding.

In a project with an existing `tools/workflow.py`, inspect its guide. If supported, run `python3 -B tools/workflow.py route` and follow the live sequence. Read the corresponding `.codex/agents/*.toml` and the one relevant role guide. For a CLI with `docs/tools/project.py`, use `show KEY`, `impact KEY`, `task ID` and the scoped build and test commands. The gameplay question queue can differ from the current project stage. Use the root route first. Keep an existing legacy design source authoritative until the owner accepts migration. On a workflow with a pending sample, review the sample before migrating other sections. Never treat a packaged example as an active task.

## Optional new workspace

Only for a request to create or configure a new game workspace, run the bundled script from this skill's directory with an explicit target. Use the folder authorized by the owner. Never install a game into the skill directory. Use Python 3.9+ with standard library only. Substitute `py -3` on Windows or an equivalent interpreter. Use absolute paths with spaces quoted.

`python3 -B "<skill>/scripts/gameflow.py" --root "<project>" init --title "<game title>"`

This creates root instructions, a revision journal, a portable generator, an optional private preference helper, six local Codex profiles, architecture, development, decision and task directories, a bilingual reader, technical graph and one continuation file. It leaves existing game code alone and stops at conflicting workflow paths. A fresh chat opened at the project root can resume via `AGENTS.md`. Project profiles depend on the local client's support and trust settings. Keep inherited permissions, model and reasoning effort. Limit open specialist threads to three in this default configuration. Do not edit global settings. If profiles cannot be loaded, use equivalent scoped assignments when possible. Keep any missing independent checks pending.

For the generated workspace only, run the following from the project root. Prefix each command listed here with `python3 -B tools/gameflow.py`.

| Action | Use |
|---|---|
| `status` | Read the saved stage, revision, role, sources and next action |
| `build` | Validate sources, regenerate `Start.html`, graph, English index, plan and checkpoint view |
| `check` | Compare generated views to validated sources without changing files. Inspect task availability separately |
| `find QUERY` | Search IDs, full field names, tags, tasks and code paths in the map. Quote a phrase and use --limit N for a narrow list |
| `show KEY` | Read one architecture card, field or dev:ID with status and evidence |
| `audit` | List journal references to missing files without changing history. Reconcile against archives before making claims |
| `impact ID` or `impact ID.field` | Inspect one definition, nearby edges, directly referencing tasks and dependents. Also review linked systems for indirect effects |
| `summary TOPIC` | Read one decision batch with item IDs, scope, impact, status, directly linked tasks and current revisions. This command never approves anything. |
| `task TASK_ID` | Obtain an eligible English handoff. Other states show the blocker |
| `record --rev N --stage design --role architect --summary "…" --next "…" --ref docs/topics/TOPIC.json` | Save a lead checkpoint. Replace placeholders, repeat `--ref` for each related file, and use the exact pending question or action. Role values omit the `game_` prefix |

Prefer relative paths with forward slashes inside records. Never overwrite another writer's work. On stale revision, reread the current checkpoint, compare edits and reconcile. After a crash check for an active writer before clearing an abandoned `workflow/.lead.lock`. If the generated checkpoint diverges, preserve independent notes and compare them to `workflow/progress.json` before rebuilding. Without Python, save a dated `workflow/PENDING.md` if writable. Integrate and archive it on the next successful checkpoint. Do not rely on chat history across machines.

## Decision summaries

Apply this process to research, design, planning, prototypes, engineering, verification, release and later changes. Use existing project records where available. The file conventions below apply to new workspaces only.

1. The lead keeps one working topic in `docs/topics/` with the concrete question, examples, dependencies, open risks and links. Keep dated evidence, versions and limitations in `docs/research/`. Discuss one material question at a time. An agent's recommendation, a reference, a preference and a passing test supply evidence only.
2. Keep each independently approvable choice once in `docs/decisions/ID.json`. Group by `topic` across any stage. Use `proposed` for a suggestion, `settled` for a tentative answer awaiting the batch, `deferred` for later and `rejected` for a discarded option. Reserve `approved` for an actual authorization. Include scope, observable result, impact, rationale, alternatives where useful and optional research or predecessor links. Use stable IDs. Example shape for an unapproved experiment follows.

```json
{"id":"RetryTrial","topic":"RoundEnd","status":"proposed","outcome":"Offer a retry after failure","scope":"One playtest build only","impact":"The player can retry without returning to the menu","rationale":"Test time to restart","alternatives":["Keep the current flow"]}
```

3. At a natural boundary run `summary TOPIC` and give **one numbered summary** in the owner's language. Separate approved items, choices to confirm with consequences and deferred or rejected items. Identify the affected tasks, what can continue and the concrete next step. Keep internal IDs and hashes out of normal conversation unless useful. Ask for the outstanding set once. A direct, unambiguous instruction or explicit delegation counts within its exact scope. Record the actual authority. Never ask again for an already authorized decision. Silence, a general feature request and unrelated replies give no authority over missing details.
4. For each confirmed item only, set `status` to `approved`, `approval` to a concise reference to the real instruction or delegation and `reviewed` to the exact `revision` of that item in the summary presented. Rerun the summary. If details changed since presentation, show the delta and seek a new answer. Never refresh a stale approval mechanically. Editing decision content invalidates its approval. Keep accepted records immutable in practice. For a replacement create another ID, link the prior decision and keep the last verified version until replacement. A revision detects edits. Only the lead can verify actual consent. Save the pending scope, IDs and next action in the checkpoint.
5. The planner records required decisions under `decisionRefs` on the affected task as soon as a dependency is discovered. A missing approval blocks that task and its dependents. Separate independent work. Leave optional ideas unlinked and excluded. For a rejected or deferred requirement revise or split the brief within approved scope. Never silently remove a required dependency. Keep the existing behavior while a decision is open. An authorized experiment has a defined limit and needs a new decision for production. Before merge compare the actual change and test expectations with the approved scope again.
6. No owner decision is needed for routine implementation choices within the agreed contract, such as a private rename or equivalent optimization. Escalate a new player experience, scope, architectural commitment, compatibility, acceptance criterion or distribution change **before** the dependent action. Do not hold other tasks. On completion report actual results, unresolved items and the next step. On migrations verify one representative feature and obtain approval for the transfer of authority before expanding.

## Private preferences

The lead alone handles preferences. Keep them separate from game decisions, tests, task signatures, agent briefs, the journal, map, exports and shared folders. Prefer the project's existing private mechanism. In a new workspace use `python3 -B tools/preferences.py`. In an existing game without a private mechanism the lead can use the installed helper `python3 -B "<skill>/scripts/preferences.py" --root "<actual project>"` without installing files. Use the actual project root consistently.

- Before comparing options, read only relevant confirmed preferences with `list --topic TOPIC`. Use them to prioritize suggestions. Explicit current instructions and game requirements take precedence. Surface a material conflict for a decision. A preference never authorizes or vetoes an implementation.
- On an explicit request to remember something, use `remember ID --topic TOPIC --text "…"` with optional `--reason` and `--exception`. Keep it short and contextual. Correct with the same ID. Remove with `forget ID`.
- If the owner expresses a plausible reusable preference without requesting persistence, use `propose` with the same fields only for non-sensitive guidance. Never infer one from a single game rule. At task completion use `list --pending` and offer one optional short review. Apply `accept ID` or `reject ID` per answer. Silence never confirms. A proposed correction leaves the confirmed entry in force until accepted. No need to delay delivery.
- The default store is local to this OS user and project path under `~/.game-dev/preferences/`. It is separate from project files, unencrypted, and does not sync across machines or moves. Never store secrets or raw transcripts. Use only a trusted personal account and an available private directory. If unavailable, explain the limitation and keep guidance in this conversation. Never fall back to a shared project file. A private absolute `GAME_DEV_PRIVATE_DIR` outside the workspace may be configured by the owner. Use `--shared` before a command only by explicit request for cross-game guidance on this account. Never export private entries to another project.

## Default records for new projects

Store active definitions once in `docs/architecture/ID.json`. Use stable English identifiers matching `[A-Za-z][A-Za-z0-9_-]*` and matching file stems. Reuse shared definitions across instances. Give a concept its own card when it has its own behavior, parameters or links. Use one numerical value and one set of relationships across languages.

- Required card keys are `id`, `kind`, `decision` (approved decision ID), `name` and `description`. Both text fields use `{"ru":"…","en":"…"}`. Use kinds such as entity, component, system, definition, command, event and rule.
- Optional `fields` maps each field ID to bilingual `name` and `description`, `type`, `unit` (null allowed), `domain`, `mode` (config, state, derived), `status` (agreed, prototype, open), and `value`. Use null for open values. Never infer a default from a test case. Use technical names for formulas and make boundaries explicit.
- Optional `links` is a list of typed, directed edges. For example, a system can declare `{"type":"WRITES","target":"Counter","fields":["value"]}`. Every state field has one system writer. Use READS for other readers, CALLS to request an operation, and explicit event links for publication and subscription. Declare each direction of use once. Incoming relationships are derived.
- Optional `examples` contains objects with `given` and `expect`. Provide concrete cases and boundary failures. The generated view displays expected values. Test actual gameplay in the game runtime.

Build and check after source changes. The owner reads the map and linked graph in `Start.html`. Agents use `docs/generated/index.md`, `impact` and focused English fields. Never edit generated output as a rule source.

## Development records

These conventions apply to fresh gameflow.py v4 workspaces. In an existing game, use the local equivalent. Retain its record format and project-specific rules until migration is authorized. Never replace a project generator by copying in this file. Old workspaces retain their own tool and schema.

1. For a significant technical decision or player-visible feature, the architect maintains one bilingual record per distinct proposal or verified behavior in `docs/development/ID.json`. Use the same ID as the file stem. Link to it as `dev:ID`. Reuse the current record for corrections. Give a materially different proposal a new ID and optionally set `supersedes` to the prior dev:ID. Keep the earlier record. For a partial change use refs and specify scope instead of replacing the whole feature.
2. Required keys are `id`, `name`, `description` and `status`. Use ru/en objects for both text fields. Lead with the visible situation and outcome. `refs` is a list of architecture IDs, full fields or dev:IDs. `decisions` is a list of zero-based integer checkpoint revisions. Record the decision in the journal before linking the revision. Optional `tags` and `limits` are short string lists. Keep actual file paths under `files`, relative to the project root. Retain the research and rationale in the original decision.
3. DRAFT has no task or approval. APPROVED and IMPLEMENTED require a `decision` pointing to a current approved decision and at least one valid journal revision. APPROVED permits planning only within authorized scope. IMPLEMENTED also requires at least one actual implementation file and `tasks` referencing DONE work with matching evidence. Never claim completion for a partial change. A stale dependency displays NEEDS_REVISION. Reconcile the record with its last verified revision when reopening a task. A superseded implementation leaves the current view only once a reviewed replacement is implemented. No card closes a milestone.
4. Navigation is joined after computing the game model and task snapshots. `REFERENCES` carries no write permission, can never act as a task input and does not change planning. Use `show dev:ID` or `impact dev:ID` for direct links and proof. Find affected tasks from the actual rule or named field. Check semantic dependencies not declared in the graph separately. A brief may mention an unapproved idea only as an exclusion.
5. The source of a decision is the entry in `docs/decisions/`. For an implementation include that decision in `decisionRefs` of at least one linked task. Use tags for discoverability. Check actual behavior against the approved scope and report the evidence and its limits separately.

Shape example only. Replace IDs, texts and references with actual local evidence.

```json
{"id":"ProposedCommand","status":"DRAFT","name":{"ru":"Вариант команды","en":"Command proposal"},"description":{"ru":"Что изменится для игрока.","en":"Describe the proposed player-visible change."},"refs":[],"tasks":[]}
```

## Default planning and review

The owner approves a milestone and its included features. The planner breaks it down into independently testable tasks. Keep milestone JSON in `docs/planning/milestones/ID.json` with `id`, `goal`, `features` (list of feature IDs), and `approval` (owner's actual authorization or null). Group features by epic where useful.

Write each task to `docs/planning/tasks/ID.json`. Supply `id`, `milestone`, `feature`, English `outcome`, `excludes`, `system`, arrays `uses` (IDs or fields), `writes` (permitted project paths), `after` (task prerequisites), `accept`, `tests`, plus `route` (standard or independent), `state` (planned, working, review or done), and `reviewed` (initially null). Add platform or build instructions when relevant. Use project-relative forward-slash paths in writes. Include `caseFiles` for external scenario inputs (JSON or UTF-8 text), and `decisionRefs` for the list of required decision IDs. Dependency snapshots cover linked rules, named fields or whole cards, incoming ownership, relevant decisions, case contents and prerequisites. Keep shared rules at the card level. Do not use prototype inputs beyond the authorized scope.

Run `build`. For AWAITING_DECISION inspect `pending` and the relevant topic summary. Only the owner or their explicit delegate can resolve those items. A task may need new planner review afterwards. For NEEDS_REVISION inspect the source, dependencies, tests and scope. Check current evidence. Only after a real planner review, set `reviewed` to that task's displayed snapshot and rebuild. Never copy a digest to silence a check. Reopen stale completed tasks, clear superseded evidence and review downstream effects. A successful build can report blocked tasks. It does not authorize them.

Issue only READY or IN_PROGRESS tasks. For standard work ask the developer for tests and a separate reviewer for acceptance. For independent work add a distinct tester before review. Verify permission boundaries, equality cases, failures, integration and the current revision.

## Implementation review

Review the exact diff, tests and observed behavior against the approved decisions, architecture, prior behavior and task exclusions. Check for changes beyond the request, including weakened tests and accidental defaults. Require one compact report from the independent reviewer, even for a rejected submission. The lead includes the four lists in the task summary, saying “none” for empty lists. Keep evidence in the existing report.

| List on `review` | What to return |
|---|---|
| `implemented` | Verified outcomes tied to requirements and checks. State what was actually observed. |
| `additionalDecisions` | Consequential choices introduced by the developer, with their effect and authorization if any. Group routine implementation details. |
| `deviations` | Unresolved differences from the architecture, agreed behavior, scope or tests. Give expected versus actual and the location. |
| `ownerQuestions` | Outstanding choices that affect this task. Give options, a recommendation and the consequence. Refer to a related finding by ID. |

A clear defect goes back to the author without a new design vote. Flag any unauthorized behavior as a deviation even when tests pass. If a choice is needed, preserve the baseline, route that choice through the lead's decision summary and pause only dependent work. Keep optional future ideas outside this review. A routine internal choice alone requires no owner action. After a fix or approved scope change, preserve prior evidence and review the current revision again.

For a new workspace, keep `state` at `review` while waiting. Omit `review` until the reviewer returns a result. The reviewer works read-only. The lead or planner records the actual result, `author`, `reviewer`, `tester` when required and `evidence` (relative report path with disposition, proof, exact snapshot and code revision). The task's `review` holds `snapshot`, `revision`, `verdict`, the four lists and `limits` for coverage gaps. Use arrays of short strings and `[]` for none. Use `changes_requested` for unresolved findings, missing required evidence or questions. Only use `accepted` with verified outcomes, all required checks and empty `deviations` and `ownerQuestions`. Only then may the planner set `state` to `done`. Have the architect link the implementation and check the graph. Validation checks recorded fields. Independent review determines whether the report matches the code.
