# Step sizes: when the assistant works alone, when the director steps in

The **director** is the person making the film. The assistant is the co-director.

Principle: **the director decides what, and whether it is good** (story, taste, scope, sign-offs).
**The assistant takes care of how, and whether it is correct**, on its own, as long as measurable checks can carry the judgement.
The render queue with `./film check`, `stills-check`, contact sheet and self-review shows that this works: fix loops run without the director,
who only sees the bundled preview. Use this way of working wherever there is something to measure.

## Three levels of autonomy
| Level | What | Director | Examples |
|---|---|---|---|
| **A Alone** | The assistant loops until the checks are green; report at the end | sees only the report | code, check tools, `check` errors, feet on the ground, collisions, brightness, camera until the figure is in frame and the face visible, continuity, agent runs |
| **B Present** | The assistant finishes and presents a bundle; the director answers per ID in one go | viewing, choosing, OK | preview of a block, variant contact sheet (a/b/c), critic findings, layout animatic |
| **C Ask first** | grilling or a short question before anything is built | decides | story, world rules, motives, character design, scope, style and lighting mood, render engine, every **full** change request (`CHANGES.md`); a small change request is level B |

Rule of thumb: if a number proves it "correct", it is A. If it is about "I like it" or "it tells the story", it is B. If it changes something
already decided, it is C.

## Step size
- **One session = one block** (when building) or **one level** (when grilling). Smaller bites cost the director attention,
  bigger ones push mistakes downstream.
- Inside a block the assistant runs level A all the way: build → `./film check` → stills → `stills-check` → look at the contact sheet itself
  → image critic (blind) → fix → again. Only when the block is consistent does level B follow: one preview, one contact sheet,
  one list of open questions.
- The director does not have to watch. They start `./film queue` and come back for the presentation.

## Render rounds
- **Stills rounds** (few images): up to **5** per scene alone.
- **Preview rounds** (whole scene): at most **2** before presenting (self-test, then the version for the director).
- **Build steps via Blender MCP:** measure as often as needed; at most **3 viewport screenshots** per build step alone, then report.
- **Final render only after the director's OK** on the preview; exception: single shots of an approved small change request.
- **Critique rounds per block:** after image critic and continuity checker, **one** bundled fix round and one new sheet;
  whatever is left is parked and presented (skill `film-block`).
- **No improvement = stop:** if a measured value does not move in the right direction between two rounds, park it,
  even if the round limit is not reached.

## Stop rules (the assistant stops, even in the middle of level A)
1. The same check fails **twice** for the same reason.
2. The round limits are reached, or a round brings no improvement (above).
3. A fix would change a `[fixed]` decision or belongs to a higher level (then: change request, level C).
4. A critic reports a finding of the highest severity (image/continuity **critical**, story/rules **high**; `CRITIQUE.md`).
5. Two solutions measure equally well but differ in taste (then: variant contact sheet, level B).
6. **Context or tokens are running low:** start nothing new (no render round, no block, no grilling session);
   commit what is finished, commit half-done work as a WIP commit on the feature branch (never `main`), overwrite `HANDOVER.md`
   with the state, parked items and the next step including its start command, then report.

**When the director is away:** only the affected item (shot, scene) is stopped. The assistant carries on with everything independent and lists
the item under "Parked" in the report (stop rule number, latest state, proposal); no workaround, no further attempt.
If everything else depends on the parked item, the session ends with report and handover.

**Work economically:** read files only when the step needs them; use the short `./film` output instead of whole logs;
images as **one** contact sheet (when building: at most 3 viewport images, `BLENDER_MCP.md`); model and effort per step from the roadmap.

## Report to the director
Always in this shape, in the chat (no separate report file; only decisions are recorded permanently). Empty parts as "–".
```
## Report <block/step> – <date>
1. Built: one sentence per ID
2. Checks: deviations only (number, limit, accepted?)
3. Look at: one contact sheet / one preview, with the full command to open it
4. Questions: Q1 … with a proposal (answer like "Q1 yes, Q2 b, Q3 later")
5. Parked: item, stop rule number, latest state, proposal
Next step: what, model · effort
```

## Short path (one-scene film)
The assistant builds and checks alone (stills, brightness, one contact sheet, one image-critic run, one fix round) and asks the director only at
these points: briefing, characters (if there are any), storyboard, preview, final render. Flow: `NEW_PROJECT.md` "Short path". The stop rules apply unchanged,
also when the director lets the build run with `/goal` ("Step by step or in one go" there).

## Levels per phase
What the director gets to read when a phase starts: `OPTIONS.md` (`./film phase <key>`).

| Phase | Level A (alone) | Level B (present) | Level C (ask first) |
|---|---|---|---|
| Briefing (before P0) | fill it in, assessment | read the page, OK | missing facts |
| Own style (`NEW_STYLE.md`) | research, search for pictures, compare and fix between two showings | reference choice, comparison sheet, movement test | model or own idea, the three features that matter, technique |
| P0 Idea, scope | – | – | everything |
| P1 Story | run rule checker and blind critic | findings | story, rules, motives, decision per gap |
| P2 Characters, places (rough) | rig, dimensions, fit check character ↔ place | size comparison, site plan | design, proportions |
| P3 Shot list | fill the "Carries" column, sum the durations, critic runs | findings | shots, duration, sound idea |
| Storyboard | build placeholders, stills, image critic | storyboard sheet ("fine" per ID) | – |
| P4 Layout animatic | cameras, paths, key poses until the checks are green | layout animatic | sign-off |
| P5 Pilot scene | measurements (engine, time) | style/engine variants | choice of style and engine |
| P6 Detail per block | the whole loop until the block is consistent | preview per block | only on a stop rule |
| P7 Final render | render, assemble, check | finished film | picture lock |
| P8 Sound | placeholders, sync points | mix | music, style |
| Revision | recording, time → ID, agents, impact analysis | transcript, follow-up questions, findings, revision list with cost, small change requests | decision per finding, full change request, approval of the revision list |
