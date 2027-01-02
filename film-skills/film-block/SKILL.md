---
name: film-block
description: Only for animated film projects (Blender, ./film). Builds and checks a block of scenes (P4 layout, P6 detail, revision R6) in a level-A loop up to the contact sheet with image critic (continuity checker only at milestones), one fix round, then a report.
---
# Build and check a block (level A, `STEP_SIZES.md`)

Values in `<…>` come from `HANDOVER.md` and `film.conf`. Docs named here are in `co-director/docs/`. Talk and write film documents in the film
language (`FILM_LANGUAGE` in `film.conf`).

## 0. Preconditions
- `./film status`; feature branch.
- If the assistant cannot start Blender itself, `./film queue` must be running on the director's computer; Blender MCP connected for building.

## 1. Data per scene
1. Cameras as data in the scene module (`SHOTS`), duration per scene = shot list.
2. Check the framing: image width at the target ≈ distance × 36 / focal length. If it differs from the shot list, change focal length or
   distance and present it as a decision (the shot list is signed off).
3. Scene module with stepped key poses. At the end of every shot hold all poses if the next pose is somewhere else (checks interpolate
   linearly). Give floors a height when rooms lie on top of each other.
4. `./film check` → 0 errors.
5. Put the key poses the sheet should show at ≤ the middle of the shot (a still is the middle frame).
6. Where the face must be visible: camera at most about 60° off the character's view direction, otherwise the picture shows the back.
   Show moving props (bell, door) across the camera; rotation around the view axis is invisible.
7. **Detail with animation (P6):** check expression names against the character's controls before rendering; offsets as a share of the shot
   length instead of fixed frames (short shots); on stepped terrain key the ground every frame; set expressions neutral at the start of every
   shot, a reaction comes after its trigger; "looks at X" with the camera behind the character: body to the camera, head to X (≤ 60°);
   dark character against a bright background (sky instead of trunk).

## 2. Measure before rendering (gate 0b)
- Via MCP (`BLENDER_MCP.md`): hidden heads, head not in frame, share of the frame.
- Over the shoulder through a window: foreground character beside the view axis, camera higher than their head.
- A probe measures only the middle frame; lay out pans so that the middle shows the main thing.
- Character measures from the build, not guessed.
- A probe does not see light: brighten faces with a helper light when backlight threatens.
- Share of the frame alone is not enough: the back of a head with 33 % counts as "visible". Check face and view direction.

## 3. Render and numbers
`./film check <S>` → `./film stills <S>` (`--queue` if Blender cannot be started here, then `./film wait`) → `./film stills-check <S…>`.

## 4. Sheet and critique (once per block)
- **Look yourself first:** read the first sheet once and fix the gross things (camera inside objects, floating figures, only sky) before the
  agents get it; that saves an agent round.
- Keep the sheet small (`LOOP.md` rule 11d): from previews `FRAMES=3 ./film sheet-block <TAG> <SCENES…>` (1200 px, one row per shot), from
  stills `./film variants <stills> --labels <ID,ID,…>`; cut into parts of ≤ 10 rows.
- Moving pictures from your computer into a cloud container: use a **new file name** per round.
- **Animation needs 3–5 pictures per shot** (a→e); a middle picture does not show whether a wave or head turn can be read. Before the first
  preview render stills at 3 moments per shot (cheap) instead of several preview rounds. All previews of a block under **one** tag.
- Check shine and brightness per character in the final picture (mean per shot from `stills-check`; outliers first).
- Start agents without this conversation (Codex: `fork_turns="none"`), otherwise the blind ones are not blind.
- `film-image-critic` (blind, only the sheet with IDs, framing, duration) **only on the first sheet of the block**.
  `film-continuity-checker` **not per block** but once per phase over the whole film.
  Both get the list "known/parked" from `HANDOVER.md`/`CRITIQUE.md` in their task and report only new things. If the agent types are not
  registered, start a general agent with the prompt from the agent file and its model. Name the film language in the task.
- Tell the image critic that several pictures per shot are a time sequence (movement checklist) and where the camera moves.
  It cannot see full speed: the director checks that in the preview; say so in the report.
- Findings with source, severity, points, verdict and decision into `docs/story/CRITIQUE.md`.

## 5. One fix round, then park
- Critical and high first. All measurable fixes (camera, position, light) in **one** round, render again, look at **one** new sheet yourself (no agents).
- What remains is parked (stop rules 1/2) and presented to the director with a proposal. Changes to the shot list only by change request.

If the sheet is a sign-off and there is an earlier version: `./film compare` with two runs (`CRITIQUE.md`, "Before/after").

## 6. Wrap-up
The director reviews with `./film review`, one scene per round; after their "done" read `./film comments <S>`, after fixing `--implemented`
(flow and stop rule: `REVIEW.md`). One commit per intention, `LESSONS.md` (with a "Cost:" line: tokens of the main session estimated, agents
measured, render time), roadmap, overwrite `HANDOVER.md`; report as in `STEP_SIZES.md` with open questions as a list.
For orientation: a check round is about 5,000 tokens, a sheet plus two agents about 150,000 tokens per block.
