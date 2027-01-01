# Project setup and work cycle

[Select one workflow](#select-one-workflow) · [Optional new workspace](#optional-new-workspace) · [Decision summaries](#decision-summaries) · [Summary review](#summary-review) · [Private preferences](#private-preferences) · [Default records for new projects](#default-records-for-new-projects) · [Development records](#development-records) · [Default planning and review](#default-planning-and-review) · [Implementation review](#implementation-review)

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
| `status --brief` | Read the verified checkpoint once with current blockers and pending review metadata. Use full status for the contents of open batches. |
| `build --brief` | Validate sources, regenerate `Start.html`, graph, English index, plan and checkpoint view |
| `check --brief` | Compare generated views to validated sources without changing files. Inspect task availability separately |
| `find QUERY --index` | CSV of matching cards. Read totals and continuation on stderr. Pass `--offset N --limit N` or `--all` for complete coverage. Use full find for localized names. |
| `show KEY` | Read one architecture card, field or dev:ID with status and evidence |
| `audit` | List journal references to missing files without changing history. Reconcile against archives before making claims |
| `changes` | Compare the on-disk implementation with the last accepted files, including untracked additions and removals |
| `submission TASK_ID` | Freeze the review inputs for a task in review before entering the independent verdict |
| `changes TASK_ID` | Preview a seal for a separately reviewed submission. Record the verified result in the task before completion |
| `impact ID` or `impact ID.field` | Inspect one definition, nearby edges, directly referencing tasks and dependents. Also review linked systems for indirect effects |
| `history DECISION_ID` | Read a decision chain and the reasons for replacements on demand. |
| `summary TOPIC` | Read one decision batch with item IDs, scope, impact, status, directly linked tasks and current revisions. This command never approves anything. |
| `behavior ID` | In 1.3+ check the behavior record and its current authority before planning. Resolve problems before issuing work. |
| `task TASK_ID` | Obtain an eligible English handoff. Other states show the blocker |
| `present TOPIC BATCH --scope ordinary` | Freeze choices before asking. Select the actual scope and follow Summary review. |
| `review-summary BATCH --snapshot HASH --reviewer ID --source "…" --note "…"` | Record a real independent check. Include all gaps. |
| `review-mode all` or `review-mode selective` | Change the persistent policy on explicit request. |
| `resolve BATCH --approve A --defer B --authority "…"` | Save the real authority and selected item IDs. Repeat flags as needed. Use `--reject ID` for explicit rejections. |
| `record --batch BATCH --rev N --stage design --role architect --summary "…" --next "…" --ref docs/topics/TOPIC.json` | Save a lead checkpoint. Replace placeholders, repeat `--ref` for each related file, and use the exact pending question or action. Role values omit the `game_` prefix |

Prefer relative paths with forward slashes inside records. Never overwrite another writer's work. On stale revision, reread the current checkpoint, compare edits and reconcile. After a crash check for an active writer before clearing an abandoned `workflow/.lead.lock`. If the generated checkpoint diverges, preserve independent notes and compare them to `workflow/progress.json` before rebuilding. Without Python, save a dated `workflow/PENDING.md` if writable. Integrate and archive it on the next successful checkpoint. Do not rely on chat history across machines.

## Effort and context

Inherit the user's model and reasoning settings by default. When supported and allowed by the user, use medium effort for a bounded lookup, mechanical edit or repeatable test. Retain high effort for architectural decisions, ambiguous implementation work, independent risk reviews and migrations. Let scope and uncertainty guide the choice. Never change global settings or assume an effort level is supported. Give each specialist the minimum relevant source material and reuse verified results.

For generated 1.2+ projects prefer the concise commands above. Keep the detailed commands for earlier versions, requested evidence, ambiguous results and exact snapshots. A brief plan compares with the previous generated plan, which can be missing or stale. Inspect changes at build time. An unchanged check after a build describes the rebuilt plan. Never infer permission or historical behavior from a delta. Read full sources for affected items.

Give specialists one English assignment, for example `{"role":"tester","revision":24,"task":"RUN-4","inputs":["Run.speed","RUN-4"],"writes":["tests/run.py"],"accept":["boundary speed"],"return":["observations","gaps","evidence"]}`. Include the actual scope, constraints and authority. Do not send private preferences, chat dumps or unrelated records. A reviewer derives expectations from source and inspects the actual diff independently. Return a short result with log paths, warnings, skips and all failures. Revalidate after compaction, source or branch changes.

## Decision summaries

If waiting for an answer after presenting a batch, leave the question, batch ID and owner-dependent next step in the lead checkpoint. Use the supported progress-only note while no answer is recorded. Do not treat a proposal as approval. A saved response requires the actual linked batch. On resume, inspect any open batch even when a previous next step is still displayed.

Apply this process to research, design, planning, prototypes, engineering, verification, release and later changes. Use existing project records where available. The file conventions below apply to new workspaces only.

1. The lead keeps one working topic in `docs/topics/` with the concrete question, examples, dependencies, open risks and links. Keep dated evidence, versions and limitations in `docs/research/`. Discuss one material question at a time. An agent's recommendation, a reference, a preference and a passing test supply evidence only.
2. Keep each independently approvable choice once in `docs/decisions/ID.json`. Group by `topic` across any stage. Use `proposed` for a suggestion, `settled` for a tentative answer awaiting the batch, `deferred` for later and `rejected` for a discarded option. Reserve `approved` for an actual authorization. Include scope, observable result, impact, rationale, alternatives where useful and optional research or predecessor links. Use stable IDs. Example shape for an unapproved experiment follows.

```json
{"id":"RetryTrial","topic":"RoundEnd","status":"proposed","outcome":"Offer a retry after failure","scope":"One playtest build only","impact":"The player can retry without returning to the menu","rationale":"Test time to restart","alternatives":["Keep the current flow"]}
```

3. At a natural boundary inspect `summary TOPIC`, then prepare the batch and follow [Summary review](#summary-review) before giving **one numbered summary** in the owner's language. Separate approved items, choices to confirm with consequences and deferred or rejected items. Identify the affected tasks, what can continue and the concrete next step. Keep internal IDs and hashes out of normal conversation unless useful. Ask for the outstanding set once. A direct, unambiguous instruction or explicit delegation counts within its exact scope. Record the actual authority. Never ask again for an already authorized decision. Silence, a general feature request and unrelated replies give no authority over missing details.
4. Present the frozen choices in order. Never infer approval of a missing item. Run `resolve` with exactly the selected IDs and a concise reference to actual authority, including for direct instructions. A short reply applies only to the actual question or unambiguous set. Leave unanswered items open. Do not copy private conversations into the journal. Recover an interrupted write using `status` then `resolve BATCH` without flags. Do not edit the recorded response. Use a new batch for changed proposals and a new ID with a predecessor link for replacements. Keep earlier decisions and their links intact.

   Before `record --batch BATCH`, link each accepted ID via `decision` or supplementary `decisionRefs` on at least one approved architecture or development card. Several IDs may share one card. Keep process, release and planning commitments in scoped development cards where appropriate. A development card must include the upcoming revision N+1 under `decisions`. The tool validates the prospective checkpoint before saving. Finish one response before recording the next one. Use `record --no-decisions` only for a progress note that authorizes nothing. Rebuild and check after recording. Report the verified count and pending IDs. Distinguish local writes, commits and verified remote synchronization. No tool can certify the contents of an unrecorded conversation or determine whether the owner genuinely agreed.
5. The planner records required decisions under `decisionRefs` on the affected task as soon as a dependency is discovered. A missing approval blocks that task and its dependents. Separate independent work. Leave optional ideas unlinked and excluded. For a rejected or deferred requirement revise or split the brief within approved scope. Never silently remove a required dependency. Keep the existing behavior while a decision is open. An authorized experiment has a defined limit and needs a new decision for production. Before merge compare the actual change and test expectations with the approved scope again.
6. No owner decision is needed for routine implementation choices within the agreed contract, such as a private rename or equivalent optimization. Escalate a new player experience, scope, architectural commitment, compatibility, acceptance criterion or distribution change **before** the dependent action. Do not hold other tasks. On completion report actual results, unresolved items and the next step. On migrations verify one representative feature and obtain approval for the transfer of authority before expanding.

For a decision targeting specific tasks include their IDs in `taskIds`. The prose `scope` remains the human description. Each scoped task needs approved links and a reason under `excludedDecisions` for every rejected or deferred requirement. Pending choices block their task. Never change a presented proposal in place after recording a response. Capture the unanswered remainder as presented, then resolve it separately. Use a new ID when reconsidering a recorded outcome.

The journal binds each recorded batch and the content of approved architecture and development definitions. Apply the corresponding linked changes after resolving an approval and before recording. Use `--no-decisions` for progress only. Task and evidence links may evolve independently. A generated preview cannot grant approval. A stage-end review must name the relevant active milestone when present. Clear all pending choices, open batches and outstanding implementation work first. If the owner gives a partial answer, add `--keep-open` to the stage review record. Resolve the remainder and request a new stage review before completion. A completed review alone never grants owner acceptance.

### Decision history

To change an approved rule, create a fresh decision ID. Set `supersedes` to the prior decision ID and give the reason in `rationale`. Keep the prior file and its original approval intact. Replace an entire choice only when the old scope is retired. A proposal or deferral leaves the current rule active. During capture update the relevant cards, replacing obsolete references, and reassess dependent tasks. The journal order determines which replacement took effect. Keep earlier verified implementations as evidence. A new approved rule alone cannot prove that the implementation changed.

The default topic summary excludes superseded decisions. Use `history DECISION_ID` only when context on earlier decisions is needed. A decision predecessor ID is distinct from a development card's `dev:ID` predecessor.

## Summary review

The lead determines the scope from the extent of change, affected systems, prior commitments, cost of reversal and architectural implications. Classify uncertain work as large and respect the owner’s explicit classification. Default to selective review. A large task or the end of a stage requires an independent completeness check before asking the owner. For an ordinary choice use the local checks. If a planning task is classified as large, store `"size": "large"` on the task. Linking its decision IDs promotes an ordinary summary to large automatically. The lead must identify large work when planning data is absent. Mark a stage ending explicitly. A stage name in a progress note cannot certify completion.

- For one requested check use `--review`. For an explicit request covering every future approval, set `review-mode all` until the owner requests `review-mode selective`. The current setting appears in `status`. A mode change affects future batches. To upgrade an open ordinary batch use a fresh ID with `--review --replaces OLD`.
- Use `present TOPIC BATCH --scope ordinary`, `--scope large` or `--scope stage-close`. Identify the actual author with `--author ID` if different from the lead. When `reviewRequired` is true, give a separate read-only reviewer the frozen items, snapshot, relevant owner messages, corrections and task scope. Include the applicable agreed, deferred and rejected items. For stage closure cover the stage's topics and open questions. Share only relevant excerpts. Do not copy private transcripts into the project.
- The reviewer reconstructs the choices from the source and checks for missing conditions, invented rules, reversals, incorrect statuses and ambiguities. The reviewer returns the exact snapshot, a short source reference, a finding and every gap. Missing discussion evidence is a gap. The lead records the actual result with `review-summary BATCH --snapshot HASH --reviewer ID --source "…" --note "…"`. Repeat `--gap "…"` per issue. If there is no independent reviewer or evidence, leave the review pending and continue unrelated work.
- After a report with gaps, never overwrite it with another report on the same batch. Correct omissions, keep the original report and prepare a fresh batch using `--replaces OLD`. Review the new snapshot before presenting it. Preserve existing explicit instructions without asking for the same approval again. A successful review supplies no owner authorization and cannot replace implementation review.
- For a large task or a stage ending with no new choices, use the appropriate scope and `--empty`. After a successful review run `record --batch BATCH` with the normal checkpoint flags, skipping `resolve`. This certifies only the completeness check. Preserve any separate milestone acceptance requirement. Routine progress notes can still use `--no-decisions`.

The tool checks the recorded identities, coverage report and item revisions. It cannot verify the independence of the people or agents behind those identities, read missing messages or judge the meaning of the excerpt.

### Refreshing a stage review

A stage snapshot covers recorded decision receipts across topics, approved definitions, planning inputs, implementation files and review evidence. Progress-only notes and generated views do not change it. Historical reviews retain their recorded inputs. Never edit a report or an owner answer to refresh a review.

- If inputs change before review or before a new response, use `status` to obtain the current snapshot. Give the updated inputs and snapshot to an independent reviewer. For an unchanged set of proposals with no prior gaps, record the new result using `review-summary` on the same pending batch. For changed proposals or gaps use `present ... --replaces OLD`.
- If a response was saved before a change, preserve it with `record --batch BATCH --keep-open` and the normal checkpoint flags. Complete any required links. Use a fresh stage batch to review the resulting work before closure. Use `--empty` only when there are no new choices. Confirm that the owner's authorized scope still applies.

### Checkout policy

In a new workspace without a root `.gitattributes`, the generator writes Git rules for recognized text formats and preserves all other inputs byte for byte. Commit these rules with the baseline. Retain custom policies and LFS filters. Test both a fresh clone and a real edit with `changes` and `check`. Never alter a baseline to hide an unexpected checkout difference.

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

These conventions apply to fresh gameflow.py v5 workspaces. In an existing game, use the local equivalent. Retain its record format and project-specific rules until migration is authorized. Never replace a project generator by copying in this file. Old workspaces retain their own tool and schema.

1. For a significant technical decision or player-visible feature, the architect maintains one bilingual record per distinct proposal or verified behavior in `docs/development/ID.json`. Use the same ID as the file stem. Link to it as `dev:ID`. Reuse the current record for corrections. Give a materially different proposal a new ID and optionally set `supersedes` to the prior dev:ID. Keep the earlier record. For a partial change use refs and specify scope instead of replacing the whole feature.
2. Required keys are `id`, `name`, `description` and `status`. Use ru/en objects for both text fields. Lead with the visible situation and outcome. `refs` is a list of architecture IDs, full fields or dev:IDs. `decisions` is a list of zero-based integer checkpoint revisions. Link the upcoming journal revision when preparing a card for a new approval. Optional `tags` and `limits` are short string lists. Keep actual file paths under `files`, relative to the project root. Retain the research and rationale in the original decision.
3. DRAFT has no task or approval. APPROVED and IMPLEMENTED require a `decision` pointing to a current approved decision and at least one valid journal revision. APPROVED permits planning only within authorized scope. IMPLEMENTED also requires at least one actual implementation file and `tasks` referencing DONE work with matching evidence. Never claim completion for a partial change. A stale dependency displays NEEDS_REVISION. Reconcile the record with its last verified revision when reopening a task. A superseded implementation leaves the current view only once a reviewed replacement is implemented. No card closes a milestone.
4. Navigation is joined after computing the game model and task snapshots. `REFERENCES` carries no write permission, can never act as a task input and does not change planning. Use `show dev:ID` or `impact dev:ID` for direct links and proof. Find affected tasks from the actual rule or named field. Check semantic dependencies not declared in the graph separately. A brief may mention an unapproved idea only as an exclusion.
5. The source of a decision is the entry in `docs/decisions/`. For an implementation include that decision in `decisionRefs` of at least one linked task. Use tags for discoverability. Check actual behavior against the approved scope and report the evidence and its limits separately.

Shape example only. Replace IDs, texts and references with actual local evidence.

```json
{"id":"ProposedCommand","status":"DRAFT","name":{"ru":"Вариант команды","en":"Command proposal"},"description":{"ru":"Что изменится для игрока.","en":"Describe the proposed player-visible change."},"refs":[],"tasks":[]}
```

## Default planning and review

The owner approves a milestone and its included features. Follow [Behavior before planning](design.md#behavior-before-planning) for each affected slice. The architect checks the meaning of the recorded decisions. After a successful behavior check the planner splits only the covered outcome into independently testable tasks. Keep milestone JSON in `docs/planning/milestones/ID.json` with `id`, `goal`, `features` (list of feature IDs), and `approval` (owner's actual authorization or null). Group features by epic where useful.

Write each task to `docs/planning/tasks/ID.json`. Supply `id`, `milestone`, `feature`, `behaviorRef` (the behavior ID), English `outcome`, `excludes`, `system`, arrays `uses` (IDs or fields), `writes` (permitted project paths), `after` (task prerequisites), `accept`, `tests`, plus `route` (standard or independent), `state` (planned, working, review or done), and `reviewed` (initially null). Add platform or build instructions when relevant. Use project-relative forward-slash paths in writes. Include `caseFiles` for external scenario inputs (JSON or UTF-8 text), and a nonempty `decisionRefs` list of required decision IDs. Reuse an approved scope for routine work. Dependency snapshots cover linked rules, named fields or whole cards, incoming ownership, relevant decisions, case contents and prerequisites. Keep shared rules at the card level. Do not use prototype inputs beyond the authorized scope.

Run `build`. For OPEN_INPUT inspect `open`, the spec and source fields. Return material gaps to the architect. Recheck the linked specification during review. A changed record requires a new snapshot. For AWAITING_DECISION inspect `pending` and the relevant topic summary. Only the owner or their explicit delegate can resolve those items. A task may need new planner review afterwards. For NEEDS_REVISION inspect the source, dependencies, tests and scope. Check current evidence. For open work, set `reviewed` to the task's displayed snapshot only after actual planner review and rebuild. Keep completed evidence intact. Use a new task for a revision and review downstream effects. A successful build can report blocked tasks. It does not authorize them.

Issue only READY or IN_PROGRESS tasks. For standard work ask the developer for tests and a separate reviewer for acceptance. For independent work add a distinct tester before review. Verify permission boundaries, equality cases, failures, integration and the current revision.

## Code-to-documentation audit

The reviewer starts from the task baseline and the actual submission. Inventory tracked and new files, including scenes, input maps, resources, serialization, configuration and edited tests. Compare the changes directly before reading the developer's summary. Identify each observable effect, even when two behaviors share a file or a single line. Trace each effect to the current approved decision and each required outcome back to evidence. Keep the last verified implementation distinct from a newly approved target.

- For each task review the change and its affected boundaries. Repeat the relevant actions on the baseline and candidate, including adjacent inputs, defaults and failure cases. Test against the original expectations too. A changed assertion might hide a regression.
- At stage closure audit the affected systems in both directions. On first adoption inspect the existing implementation for undocumented rules, obsolete behavior, missing work and conflicts. Run a whole-project audit on demand. Record the inspected scope, coverage gaps, evidence and unresolved findings in the existing report. Use the same records across checks.
- Send clear defects straight to the developer. Keep the task in review and have an independent reviewer verify the corrected revision. Ask the owner only for genuine new choices or conflicting requirements. Preserve any existing authorization. Never turn observed behavior into approval. Distinguish planned work from regressions.

For an accepted task with declared writes, attach a compact `comparison` object to its `review`. Use the real baseline identifier, actual changed paths and a separate observation per effect. Match the exact declared writes. Set each observation’s `check` to an exact entry from the task’s `tests` and put observed results in the report. Link every additional decision to at least one observation. When there are none, explain this in a nonempty `review.noNewDecisions` instead. An unplanned file requires resolving the scope before acceptance. For visible or consequential effects use task decision IDs. For a behavior-preserving detail use an `internalReason` instead. A new effect lacking authorization belongs in `deviations` or `ownerQuestions` until resolved.

```json
{
  "base": "build-1",
  "files": ["src/results.ts", "tests/results.ts"],
  "observations": [
    {
      "files": ["src/results.ts", "tests/results.ts"],
      "effect": "The finished round displays its score once.",
      "check": "RoundEndScore",
      "decisionRefs": ["ShowScore"]
    }
  ]
}
```

The validator checks consistency of the submitted paths, links and observations. It cannot infer missing effects or inspect the running game. The reviewer must compare the inventory with the actual change and report any unavailable evidence. Keep a material gap in `deviations` and use `changes_requested`.

## Implementation integrity

New projects keep the starting implementation in `workflow/implementation.json`. Its digest is anchored in `workflow/progress.json`. These records describe the initial files and grant no owner approval. Leave them intact. Never use `init` or `baseline` to fix a discrepancy. On older projects follow the release migration guide first.

1. Inspect `tools/inventory.py` and project-specific exclusions. Include regular inputs of any format, including unknown and extensionless files. Known text normalizes CRLF. Unknown formats use exact bytes. Verify Git LFS content before editor tests. Exclusions cover generated workflow files, local secrets and caches, root build and dependency outputs, dedicated reports and documentation. Inspect relevant excluded paths independently. Authored nested Build inputs and text in game folders can be reviewed. Use a wrapper for engine-specific roots and exceptions.
2. Give the developer exact project-relative paths in `writes`. Use forward slashes. Separate implementation inputs from the independent report. Use a unique `reports/ID.md`, `reports/ID.txt` or `reports/ID.json` per task. Include the exact task snapshot and submitted revision as separate identifiers. Keep reports outside generated outputs. Preserve the earlier report when modifying the same source in a later task. Scope each input to one active writer. Mark a ready task `working` before editing the game.
3. Run `python3 -B tools/gameflow.py changes`. Compare the displayed changes with the actual base and submission. A scoped work in progress can be built. Unassigned changes stop the build. A strict `check` fails while implementation changes are pending. A mismatch on `status` calls for investigation before continuing.
4. Set `state` to `review`, set the evidence path and leave the `review` object absent. The independent reviewer verifies the final report and implementation using `python3 -B tools/gameflow.py submission TASK_ID`. Return the complete manifest with the verdict. The planner copies it unchanged into `review.submission` on acceptance. Never refresh it without a new review. Record the independent result as described below, including the actual files in `review.comparison.files`. On an affirmative review run `python3 -B tools/gameflow.py changes TASK_ID`. Compare the returned file hashes, report and task snapshot with what the reviewer actually inspected. The command offers a read-only preview and cannot grant approval. Re-review every intervening change.
5. Only after that verification, the planner copies the returned `seal` object unchanged into `review.seal` and sets `state` to `done` in the same task edit. The seal links the earlier receipt, before and after fingerprints, complete report and task. A missing side of a file change is `null`. For disjoint work, `otherPending` lists files outside this task. Serialize acceptance and refresh previews after a preceding receipt changes.
6. Run `build`, then `check`. The latter requires all pending files to be accounted for and every task claiming completion to be current. The lead records the checkpoint and the architect updates the linked development card. Never regenerate a seal to clear a mismatch. A fingerprint detects drift. Human review still determines whether the first submission faithfully implements an approved decision.
7. Preserve completed tasks and receipts. If a change to the authorized scope makes old evidence stale, review the impact and explicitly retire the superseded task by changing only its state to `historical`. It retains the full audit trail and cannot satisfy an active prerequisite. Plan a fresh task and recheck all dependents against the new scope. Establish a separate implementation task for a later change to a previously reviewed file.

## Implementation review

Review the exact diff, tests and observed behavior against the approved decisions, architecture, prior behavior and task exclusions. Check for changes beyond the request, including weakened tests and accidental defaults. Require one compact report from the independent reviewer, even for a rejected submission. The lead includes the four lists in the task summary, saying “none” for empty lists. Keep evidence in the existing report.

| List on `review` | What to return |
|---|---|
| `implemented` | Verified outcomes tied to requirements and checks. State what was actually observed. |
| `additionalDecisions` | Decision IDs of consequential developer choices. On acceptance each must also be in the task decisionRefs. Explain effects and authority in the evidence. Keep routine details in the report. |
| `deviations` | Unresolved differences from the architecture, agreed behavior, scope or tests. Give expected versus actual and the location. |
| `ownerQuestions` | Outstanding choices that affect this task. Give options, a recommendation and the consequence. Refer to a related finding by ID. |

A clear defect goes back to the author without a new design vote. Flag any unauthorized behavior as a deviation even when tests pass. If a choice is needed, preserve the baseline, route that choice through the lead's decision summary and pause only dependent work. Keep optional future ideas outside this review. A routine internal choice alone requires no owner action. After a fix or approved scope change, preserve prior evidence and review the current revision again.

For a new workspace, keep `state` at `review` while waiting. Omit `review` until the reviewer returns a result. The reviewer works read-only. The lead or planner records the actual result, `author`, `reviewer`, `tester` when required and `evidence` (relative report path with disposition, proof, exact snapshot and code revision). The task's `review` holds `snapshot`, `revision`, `verdict`, the four lists and `limits` for coverage gaps. Use arrays of short strings and `[]` for none. Use `changes_requested` for unresolved findings, missing required evidence or questions. Only use `accepted` with verified outcomes, all required checks and empty `deviations` and `ownerQuestions`. The planner must verify and record the seal before setting `state` to `done`. Have the architect link the implementation and check the graph. Validation checks recorded fields. Independent review determines whether the report matches the code.
