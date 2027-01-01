# Decisions from concept to release

Read only the section the question needs. Adapt to the team's engine, genre, budget, controls, platform, audience and accessibility needs. Keep existing gameplay intact when the request is isolated.

## Behavior before planning

A request to build a mechanic opens a design conversation whenever the player experience is underspecified. The lead owns that conversation in the owner's language. Use the existing architect during delivery too. Start this work before splitting tasks, assigning implementation, changing assets, building an engine demonstration or asking for scene acceptance. Keep the current milestone and any unrelated progress.

1. **Investigate first.** Read relevant decisions, examples, current controls, code and playtest evidence. Trace a player action through feedback, interruption, failure and recovery. Separate approved rules, current observations, missing decisions and tuning. A prototype default, technical success or broad feature approval cannot settle a design choice.
2. **Lead the discussion.** If the outcome is unclear, give a short ordered outline of the meaningful topics. Start the most consequential one immediately. Show a concrete player situation, compare viable outcomes and their trade-offs, recommend one with a reason and ask one focused question. Do not send an empty questionnaire or ask the owner to supply the analysis. Save the answer and precise next question for resumption. Research only when it will inform a choice. On a new request check for this step even if the previous checkpoint named a planner or developer.
3. **Agree once.** At the boundary give one numbered specification covering what the player does and sees, relevant edge cases, alternatives rejected, authorized experiments, exclusions and how to verify the result. Use the existing decision and review process. Keep prior approvals and direct instructions. Ask only for outstanding choices. Record each real answer and link its current decision. A provisional answer does not publish the whole topic.
4. **Check before handoff.** Keep one small behavior record per independently decidable slice. Reuse it across technical tasks. Run the behavior check below before decomposition and recheck before work. Only plan the covered scope. If an issue emerges later, keep unrelated work moving and return the new choice to the lead before dependent changes. A passing check cannot assess the meaning of prose. The architect and reviewer must match every material effect to its actual authority.
5. **Play and accept.** Verify the technical tasks independently. Bring the owner one playable outcome with focused checks and known limits. Avoid repeated owner sign-off on internal tasks. Where practical expose approved tuning variables in the editor or a reversible configuration, compare them in one scene, and record the selected values separately after the playtest. Keep experiments isolated until final behavior is approved. Only the owner accepts the mechanic or stage.

### When to skip the conversation

- Already specified behavior, a bug fix restoring an approved outcome, or internal work preserving behavior can proceed under existing authority. Cite the source, expected result and regression check. Reuse an accurate record or write the smallest one from existing decisions. Never ask again simply to fill a form.
- A delegated choice must name the actual grant, scope and limits. A tuning experiment needs explicit permission for that experiment, the variable, setup, observation and next decision. An unresolved control scheme is not a tuning value. Deferring a question alone does not permit a default. Only unblocked slices proceed.
- Keep an open question on the blocked slice until answered or explicitly carved out. If different exceptions have different authority, create separate slices. Use new IDs when replacing a record used by completed tasks. Keep the original evidence intact.

If an older, exact approval covers a fix but cannot be linked to a new task under its original scope, cite that approval and the immutable source in the new scoped record. Use only a verifiable existing grant that actually covers the work. Preserve its date and provenance, and use the standard capture checks. Never invent a fresh response, extend a narrow approval or treat observed behavior as consent. Flag a genuine gap for the owner.

### Example conversation

The owner requests camera zoom. Check existing controls first. If the anchor is unspecified, describe the player inspecting a character near the edge of the screen. Zooming toward the center can move the character out of view. Anchoring at the cursor keeps that point visible but needs a fallback over empty space. Recommend an anchor given this game's input and ask which behavior the owner wants. Save a follow-up about the fallback only if relevant. Leave sensitivity for an authorized trial. These examples supply no game rules.

### Behavior record

Use `docs/planning/behavior/ID.json`. Use a stable English ID beginning with a letter, followed by letters, digits, underscores or hyphens. Match the filename, feature ID and exact decision references. Each task carries `behaviorRef` with that ID and includes the required decisions in its own `decisionRefs`. Keep the actual authority in the decision ledger. Do not duplicate its approval state in a spec.

```json
{
  "id": "InspectZoom",
  "feature": "Inspect",
  "mode": "specified",
  "situation": "The player zooms over a visible ground marker near the screen edge.",
  "expected": "The same marker remains under the pointer during the zoom.",
  "decisionRefs": ["ZoomAnchor"],
  "questions": []
}
```

All seven fields are required for readiness. Record unresolved questions as strings, not placeholder approvals. Missing or open input blocks dependent tasks. Use one of these modes.

| Mode | Additional required input |
|---|---|
| `specified` | None. The existing or newly approved decisions define the result. |
| `preserve` | `baseline` names the existing requirement or evidence for the unchanged outcome. |
| `playtest` | `trial` contains nonempty strings `variable`, `setup`, `observe`, `decide`, `authority`. |
| `delegated` | `delegation` contains nonempty strings `scope`, `limits`, `authority`. |

Keep every material pre-task question linked to the slice until it has a recorded outcome. Include all current direct approvals in the spec. A linked open proposal still blocks work if someone removes its text from `questions`. Document exclusions from linked deferred or rejected decisions in each consuming task's `excludedDecisions`. Keep unrelated decisions outside this record.

For either exception, `authority` is an explicit grant in `decisionRefs`. Compare its actual text with the permitted work. Never relabel a general approval as an exception. Open or deferred decisions cannot supply this authority.

### Check the slice

In generated 1.3+ workspaces, use `python3 -B tools/gameflow.py behavior ID` from the game root. Check the actual situation, result, decision scope and unresolved questions before decomposition. For new pre-task decisions include `behaviorRef` with the exact behavior ID and describe the feature scope without guessed task IDs. Keep this link on open choices too. Reuse earlier approved decisions only within their actual scope. Capture them through the existing decision process. Link each consuming task only after the check. Keep one spec per coherent behavior. For older or custom games use their local equivalent or check the same fields manually and report any automation gap. Never initialize over an existing game.

## Catch unapproved choices at handoffs

Use one summary per topic or task. Group the choices that actually change the result. Skip approval requests for work already authorized or delegated. Keep unrelated work moving. These checks guide the lead and all specialists.

| Stage | Watch for | Response |
|---|---|---|
| Research and concept | A reference or an agent's assumption becomes a requirement | Mark evidence and uncertainty. Propose a local decision separately. |
| Design and architecture | A sample number turns into a default or a technical constraint changes gameplay | Identify the consequence, affected systems and alternatives before publishing a rule. |
| Planning | An extra feature slips into acceptance criteria or a difficult case disappears | Compare the brief and exclusions to the milestone. Return the difference to the owner. |
| Engine work and prototypes | A convenient experiment survives into the real game | Bound the trial by scope and end condition. Record the observed result. Only promote an accepted choice. |
| Implementation and fixes | A refactor changes a visible outcome, compatibility or a budget | Implement literal approved behavior. If ambiguous, preserve it and isolate the question. |
| Tests, review and balance | Tests are rewritten to match a bug or a playtest value becomes permanent | Keep the prior expectation, report the discrepancy and propose any changed target. |
| Migration, release and support | A save breaks, a platform is dropped or an internal build is distributed | Review impact, recovery and scope. Verify consent for the specific migration or publication. |
| Handoff | A previous suggestion, personal preference or passing test becomes a game rule | Resume from evidence and decision IDs. Keep unresolved items open. |

## Define the experience

- Describe a moment the player can recognize. Identify the decision, feedback, likely next action, failure or recovery, and why another attempt might be interesting. For noncompetitive or open-ended games do not impose a win condition.
- Find the biggest untested assumption. Choose a tiny playable loop that can contradict it. Define what to observe in a playtest, a time or scope limit, and the decision the result will inform. For a solo creator prefer a few reusable interactions over speculative content volume.
- Discuss one issue at a time. Give a concrete situation, a recommendation, its cost and one or two real alternatives if useful. If the owner asks for a full plan, deliver it. Do not turn the plan into a forced interview.
- For references, separate the player's impression, evidence from a particular version, and the proposed original implementation. Use reliable sources and reproducible observations. Respect rights in game assets and music. Record uncertainty, including disagreement between sources.

## Model a mechanic

Follow one input end to end. Specify preconditions, authority, resource costs, target selection, action duration, interruption, state changes, feedback and recovery. Include what happens on cancellation or repeated delivery. Derive tests from a concrete initial state, action and expected result. Distinguish an authored default, current runtime state, calculated value and unknown. Never turn example inputs into defaults.

Use one authoritative writer for each mutable field. Model additional influences as explicit rules or modifiers. Keep permanent progress separate from temporary penalties, equipment and capabilities. Specify units, operator order, stacking, minimums, rounding and equality at thresholds. For a threshold test the nearest values below, equal and above. For simultaneous changes define ordering and whether effects use pre-step or updated state. Preserve repeatable seeds when randomness matters.

When discussing additions, ask which existing systems can consume the result. Add a reusable event when it has a clear consumer and contract. Keep storage, simulation and presentation separable where useful. Prefer a simple modular design that fits this game's scale. Do not impose a networking layer, complex entity framework, crafting system or quests on an unrelated game.

## Before and after the first playable build

- Start from one player-visible situation. Keep the owner's desired outcome, the last tested behavior, the proposed alternative and its rationale identifiable. A choice of engine, technical constraint, input action, camera mode, feedback or asset workflow may warrant a development record. Group trivial implementation details under the relevant feature. Store actual constants once in their authoritative source.
- Split unresolved topics into design questions answerable now and tuning questions requiring a playtest. For tuning, save the setup, variable, observation and next decision. Continue independent work. A suggested value grants no approval.
- Test one concern beyond the data model. For example, a pause test should compare both simulation state and the visual phase before, during and after resume. Identify physical input, injected events, automation, static analysis and untested paths separately. A pass at one level cannot be reported as a pass at another.
- For a transfer, verify a fresh checkout including project metadata and externally stored assets on the relevant machines. Compare generated outputs and inspect content independently. Record an archive pointer for moved evidence and any unavailable history. Never assume a source bundle contains external large-file objects. Do not require a particular VCS or engine.
- When a reusable workflow gap is found, record the symptom, project-specific fix, portable lesson, regression case and remaining limitation with the relevant checkpoint. Exclude client data from any generic template. Only change a shared workflow when requested.

## Choose relevant engineering questions

| Area | Probe |
|---|---|
| Controls and game feel | Which input is buffered, what cancels it, when does the player see or hear feedback, and what happens with alternate controls? |
| Camera and perception | Which facts exist, which are known to a character or team, and which may appear on screen or be sent to a client? |
| Combat, movement and physics | Which collision or action step changes state, which animation communicates it, and how do timing and framerate interact? |
| AI and jobs | Who owns the target or reservation, when can a job be interrupted, and what happens after failure, despawn or path loss? |
| Economy and inventory | Where do items enter and leave the world, who owns a transfer, and can retrying it duplicate resources? |
| Construction and territory | How are placement, adjacency, splitting, merging, ownership, access and destruction related? |
| Content and progression | Which definitions are shared, which state belongs to an instance, and how does old content survive a rule change? |
| Co-op where applicable | Separate control from ownership. Define authority, information boundaries, clocks, disconnects, late joins, pause, recovery and replay of duplicate commands. |
| Saves and simulation | Test saving mid-action, stable IDs, migrations, machine restart and returning to a region after a large time step. |
| Performance | Choose a representative busy scene and target hardware. Measure frame time, memory, load and relevant simulation budgets before optimizing. |

## Build and accept

1. Choose a thin playable slice. State scope, exclusions, applicable decisions, tasks that must finish first, editable paths, measurable acceptance and build or playtest commands. Prefer one end-to-end behavior before scaling content.
2. Use existing build, scene, asset import and test conventions. Keep project resources and import metadata consistent. Test the changed path through the real controls and rendering if possible. Define expected results independently of the implementation. Include regression, accessibility and platform coverage proportional to risk.
3. For complex work such as authoritative multiplayer, save migrations or interactions across simulation steps, assign independent test design. Give the tester the requirements before the implementation. The reviewer must be distinct from both author and required tester. Record revision, relevant fixtures, commands, observed outcomes, untested paths and any reason to return the work.
4. When a rule changes, find its readers, writers, affected examples and dependent tasks. Invalidate outdated evidence and recheck boundaries. A graph can reveal dependencies. It cannot certify correctness.
5. For a release, verify target builds, input devices, onboarding, persistence, crash recovery, performance, licensing and rollback with the appropriate platform-specific evidence. Distinguish a design review, an automated test and an actual playtest. Publishing to a store or distributing files to others requires its own authorization.
