# Decisions from concept to release

Read only the section the question needs. Adapt to the team's engine, genre, budget, controls, platform, audience and accessibility needs. Keep existing gameplay intact when the request is isolated.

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
