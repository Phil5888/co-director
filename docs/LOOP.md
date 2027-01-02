# Render loop with the assistant (saving tokens)

For all films; a film's measurements and findings go into its `docs/LESSONS.md`.
Building and measuring in the running Blender UI: `BLENDER_MCP.md`. This file is about renders.

Goal: the assistant starts renders, waits, judges, fixes and repeats until the worst mistakes are gone.
Rendering costs no tokens (it runs on your computer, the scripts are reproducible). Tokens are spent on **waiting, reading results and
thinking**. The rules aim at that.

## One pass
```
change (data values)  →  ./film check  →  (while building: measure via MCP, gate 0b)  →  ./film stills --queue  →  ./film wait  →  number gates  →  (only if needed) 1 contact sheet  →  next change
```

## Rules for few tokens
1. **Waiting costs almost nothing if it blocks.** `./film wait` blocks up to 170 s in one call and prints one line
   (`DONE … in 41 s` / `ERROR …` / `STILL_OPEN …` / `STUCK …`: nobody is working on the job). No asking in the chat, no guessing. Longer renders: several `wait` calls in a row
   (about 100 tokens each) or a scheduled wake-up, then nothing is spent until the render is finished.
2. **Render cheaply.** Stills instead of animation, one picture per shot (middle), 25–50 % resolution, few samples, EEVEE.
   Goal: under 2 minutes of waiting per pass.
3. **Numbers first, pictures second.** Gates in this order, each prints one line per problem and stays silent if all is well:
   | Gate | Tool | What it catches | Cost |
   |---|---|---|---|
   | 0 | `./film check` | face to camera, line of sight, prop hidden, character size, frame area, dry run | text, about 50–300 tokens |
   | 0b | measuring via Blender MCP (`mcp_run.measure`, `dist`, `bones`; `BLENDER_MCP.md`) | sizes against doors, stairs, props; intersections; bone positions in the built object | text, about 100–300 tokens |
   | 1 | `./film result` | Blender errors, warnings, duration | text, about 100 tokens |
   | 2 | `stills_check.py` | too dark, too bright, too flat | text |
   | 3 | `render_diff.py` | a change has no effect at all (difference ≈ 0) | text |
   | 4 | ID mask (not built yet, see 5) | character/prop visible, hidden, too large, face in frame | text |
   | 5 | **one** contact sheet per scene (`./film sheet`) | everything numbers cannot see | image, about 1,000–2,000 tokens |
   | 6 | the director with `./film review` (`REVIEW.md`) | taste; comments afterwards via `./film comments SCENE` | text |
   Look at a picture only when gates 0–4 are green and the question remains ("does it look good?"). Never single stills one after another.
4. **Keep output small.** Tools print only problems plus a summary line. Never read whole logs (`./film result` shows only error/warning lines).
5. **ID pass instead of pictures (idea, not built).** The build script additionally renders a flat picture per shot with one colour per object
   (Workbench, object ID, no light, seconds). A Python tool counts visible pixels, bounding box and overlap per character/prop and reports e.g.
   `S01-02: pot 3 % visible (expected ≥ 40 %)`. It would replace most "look at the picture" steps with numbers.
6. **Fixed corrections without a model.** What can be calculated, a script does: exposure towards a target brightness (factor from
   `stills_check`), searching a new camera position, searching an arm path. The assistant decides only when no fixed fixer applies.
7. **Changes as data.** Camera, light, durations, paths in small data files, changed by targeted replacement; do not re-read large files.
8. **Keep the context clean.** One loop = one short session starting from `HANDOVER.md`. No raw PNGs in the context, only contact sheets.
   Optionally a cheaper model (Sonnet low/medium) for the loop, Opus only for design work.
9. **Hard limits:** render rounds and stop rules from `STEP_SIZES.md`, then report to the director; render only through `./film`
   (reproducible, one log per job).
10. **Light without blotches.** Film light comes from a source that exists in the world (lantern, moon, opening), and its edge is never seen
    as a circle or blotch: no point lamp close to a wall, spots only wide (≥ 30°) and very soft (blend 1.0, shadow radius ≥ 0.5 m), better
    area or sun light through openings. No area light right in front of a wall either (it draws a fan); a large area under the ceiling looks
    like lamp light. Night scenes stay dark with one visible source instead of fill light; the mean value per shot (`stills-check`) shows outliers.
11. **Use review agents sparingly** (one agent round per block costs 160–180k tokens, looking yourself 2–5k):
    a) `film-continuity-checker` only at milestones: once per phase over the whole film, not per block (if needed only for scenes whose
       layout changed).
    b) Both agents get the list of "known/parked" items (from `HANDOVER.md` and `CRITIQUE.md`) in their task and report only new things.
    c) Agents only on the **first** sheet of a block; fix rounds are checked by the assistant itself (numbers + one sheet).
    d) Keep sheets small: 3 pictures per shot, 1200 px wide (`FRAMES=3 ./film sheet-block …`); cut into parts of ≤ 10 rows.
    e) Cost per session as one line "Cost:" in `docs/LESSONS.md` (main session estimated, agents measured, render time).

## Work in the background: check it now and then
A hung render looks like a long one. Nobody notices it unless somebody looks, and waiting for a "finished" message is not looking.

**What the tools already stop.** Every Blender call through `./film` runs without input, ends with an exit code on a script error, and is
stopped with `HUNG` when it prints nothing and writes no file for `STALL_TIMEOUT` seconds (`film.conf`). This only holds through `./film`:
**never call Blender directly.** Own scripts (checks, probes, measurements): `./film blender SCRIPT.py` (with a file:
`./film blender FILE.blend SCRIPT.py`).

**What the assistant does itself**, in a single chat, in a thread and as coordinator:
1. When starting something in the background (render, command, agent, thread), say how long it should take.
2. Look once that time has passed, and also whenever the director writes while it is still running. `./film running` prints one line per
   render with its age and its last progress, plus jobs that wait for a queue that is not running (about 50–100 tokens).
3. Past twice the expected time, or `STUCK`: find out why (`./film result`, the end of the output), stop it, fix it, tell the director in one
   sentence. Do not just go on waiting.
4. Other commands of your own (installs, downloads, loops) get a time limit when you start them.

Do not poll in a loop: a few single looks cost almost nothing, one every few seconds does.

## How the assistant reaches Blender
| Way | Needs | Use |
|---|---|---|
| **Queue** (`./film queue`, jobs in `jobs/pending/`) | the director starts `./film queue` once; computer stays awake (the queue uses `caffeinate` on macOS) | **default for the loop**: robust, reproducible, logs as files |
| Blender MCP interactive (`execute_blender_code`, screenshots) | Blender running (throwaway window), add-on active, server on port 9876 | **default for building, measuring, investigating**, via `tools/mcp_run.py`; never for renders (`BLENDER_MCP.md`) |
| Blender MCP CLI (`*_for_cli`) | `BLENDER_PATH` for the MCP server and a saved `.blend` | **not used** (`BLENDER_MCP.md` "Measuring without a window") |

**The session renders itself:** if `./film queue` is running, the assistant drops jobs, waits for `jobs/done/*.status`, checks numbers and sheet and
fixes things within the limits of `STEP_SIZES.md`.

**Scene folders for corrections:** after every preview, `renders/scenes/<SCENE>/` is created (latest render as MP4, every frame as
`<shot>_+<second>s_f<frame>.jpg`, `INFO.txt` with tag and git state). The director pulls single frames from it as screenshots into
corrections; the file name says shot, time and frame. Several versions to choose from: `./film preview SCENE TAG --variant` puts
`renders/scenes/<SCENE>_<TAG>/` next to it. Afterwards: `./film frames SCENE TAG`.

Smoke test of the queue: `./film smoke`, then `./film wait`, `./film result`.

## Close-ups, intersections and frozen figures
Close-ups in tight rooms rarely fail because of the camera but because of space.
1. **A bigger close-up set instead of squeezing.** If a shot needs room (flying, turning round, taking boards off), give it its own, bigger
   piece of set (higher, wider, larger opening) used only in this scene. Outside view and close-up set need not be identical as long as the cut
   does not give away that the room grew. Measure the cause first: often it is a piece of furniture, not the wall.
2. **Check before every preview:** build with a clash check (figure in figure, figure in set, frames and depth in cm) and report stretches
   almost without movement. Up to 5–10 cm is touching (hand on a stick, sitting); above that fix it or justify it on purpose.
3. **No frozen picture:** every figure in frame does something: breathing, blinking, head, shifting weight, wings or ears twitching. Groups
   offset (own start, own duration), never all heads at once.
4. **Falling objects are separate.** Swap stacks for single parts when they topple, tipping in different directions.
