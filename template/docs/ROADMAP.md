# Roadmap (shot-driven)

Authoritative for phases and sign-offs: `co-director/docs/NEW_PROJECT.md` (P0–P8). Step sizes: `co-director/docs/STEP_SIZES.md`.

Basic idea: build what a camera sees, in the order in which mistakes would be most expensive. Building places in full before cameras and
real characters exist causes rework.
Every step: branch `feature/<name>`, ⚙️ model/effort recommended by the assistant (tables in `WORKING_RULES.md`, review: `REVIEW.md`), sign-off by
the director, `--no-ff` merge, tick off with date and hash.

**Definition of done per step:** checks run (`./film check`), docs and `HANDOVER.md` current, lessons filed, director has signed off,
merged, `./film backup`.

## Phase 0: Story
- [ ] **S0.0 Briefing** (`docs/BRIEFING.md`, `NEW_PROJECT.md` "Briefing before P0"). ⚙️ Sonnet · high
- [ ] **S0.1 Story and scene list** (grilling). Result: `story/STORY.md`, `story/SCENES.md`. ⚙️ Opus · medium
- [ ] **S0.2 Fix the scope**: maximum number of shots, characters, places, running time (for orientation: 150 s, 52 shots and 19 full
  characters were a lot for one person). ⚙️ Opus · medium
- [ ] **S0.3 Story critique 1**: blind critic on the scene list (`./film blind docs/story/SCENES.md`, agent `film-story-critic`). Gaps in
  `story/CRITIQUE.md`, the director decides per gap. ⚙️ Opus · medium

## Phase 1: Shot list and sound idea
- [ ] **S1.1 Shot list** `story/SHOTS.md`. Per shot: framing, focal length, movement, duration, **view direction and "face visible?" per
  character**, props with position relative to the character, light, sound. Grilling. ⚙️ Opus · medium
- [ ] **S1.2 Sound sketch**: list of the sounds that carry the story (`./film cue-sheet` turns the Sound column into the checklist
  `docs/sound/CUE_SHEET.md`), and temp audio sources (CC0). ⚙️ Opus · low
- [ ] **S1.3 Story critique 2**: blind critic on the shot list (`./film blind`); world rules shown before first use? Motive of every
  character in the picture? ⚙️ Opus · medium
- [ ] **S1.4 Storyboard** (`NEW_PROJECT.md` "Storyboard before building"): placeholders, one picture per shot, `./film storyboard`,
  sign-off as `story/STORYBOARD.png`. ⚙️ Sonnet · high

## Phase 2: Layout animatic with real rigs
Nothing is built in detail before the layout animatic is signed off. Criteria: `co-director/docs/NEW_PROJECT.md` "P4".
- [ ] **S2.1 Rough characters**: proportions, rig, 2–3 poses, size comparison. No expressions or cycles yet. ⚙️ Opus · medium
- [ ] **S2.2 Blockout of places**: dimensions and sight lines only, derived from the shot list. ⚙️ Sonnet · high
- [ ] **S2.3 Layout animatic** from the `SHOTS` of the scene modules: real rigs in **key poses** (stepped), paths at real speed,
  **temp audio**; sign off the timing. ⚙️ Sonnet · high
- [ ] **S2.4 Set cameras** with `./film check`; check viewpoints in tight rooms. ⚙️ Opus · medium
- [ ] **S2.5 Story critique 3 and sign-off**: the critic sees only contact sheets and sound; readability at thumbnail size; the director
  signs off the layout animatic. Only then phase 3. ⚙️ Opus · medium

## Phase 3: Pilot scene (sets the structure)
- [ ] **S3.1 One scene completely**: real characters, light, dressing, engine measurement (EEVEE vs. Cycles, one value per frame in 1080p),
  style choice for the whole film. Result: `docs/tech/SCENE_BUILDING.md` filled in. ⚙️ Opus · high

## Phase 4: Scenes (per block)
Per block: build only visible sides, detail by camera, not for completeness.
At every block sign-off an **image critique** (a fresh agent describes the contact sheet, compared with the shot list).
- [ ] S4.x … (per place or group of scenes) ⚙️ Sonnet · high (much code on a fixed structure), medium (variations)

## Phase 5: Sound
- [ ] Sound effects and music replace the temp audio; edit and mix (`SOUND.md`).

## Phase 6: Final render and finishing
- [ ] All shots in one pass (resolution, fps, denoiser), assemble, titles/credits, backup.

## Nice to have
Postponed things go here, with the step in which they apply (no separate to-do file).
