# Starting a new film

Principle: **look for mistakes where they are cheapest.** Story first, then pictures; numbers first, then renders; rough shapes with real
dimensions first, then details. Who decides what: `STEP_SIZES.md`. Ways back: `CHANGES.md`.

## Creating the project
Once per computer beforehand: install the programs (`INSTALLATION.md`); `./film doctor` says what is missing.
```
cd ~/repos/co-director && ./film new-project ~/repos/<FILM>
```
Options: `--short` (short path, below), `--lang de` (film language; without it you are asked, default English), `--style voxel` (default),
`papercut`, `felt`, `anime1`, `anime2`, `watercolor` (`styles/README.md`) or `own` (no kit, you build the style per film), `--director NAME` (how you want to be addressed),
`--name NAME` (film name, default the folder name).

With the plugin, the skill `new-film` runs this command for you (`README.md`). The target may be an empty folder.

`new-project` copies `template/` and the package (without the plugin's own files) into `<FILM>/co-director/`, adds the wrapper `./film` and makes the first commit.
**Several films in one repository:** if the target lies inside an existing git repository, no new one is created; the film is committed there, and only
its folder. Example: `./film new-project ~/repos/my-films/rain/project --name rain --short`. Open the film folder itself in the app, not the whole repository.
The template contains empty skeletons: `docs/CHANGE_LOG.md`, `docs/feedback/FINDINGS.md`, `docs/story/CRITIQUE.md`, `docs/story/STORY.md`
with sections for W/M; `.gitignore` excludes `human_input/`. Agents and skills (`film-*`, folders `film-agents/` and `film-skills/`) come with `co-director/` and are written for both assistants by `./film assistants` (`ASSISTANTS.md`).
It also brings the build script (`scripts/scenes/final/build.py`), an example scene `s00.py`, with the voxel style the voxel kit
(`scripts/voxelkit/`), and a first `HANDOVER.md`; at the end `./film doctor` runs.
Then a trial run `./film stills S00`, set `BACKUP_DIR` in `film.conf`, a private remote, and optionally (Claude only) a claude.ai project with a coordinator
(`docs/CLAUDE_PROJECT.md`): the coordinator plans and starts one thread per step with access to the film folder; the thread builds, reports
and overwrites `HANDOVER.md`.

## Film language and director
`film.conf` holds `FILM_LANGUAGE` (e.g. `en`, `de`) and `DIRECTOR` (how the person wants to be addressed; may stay empty).
The assistant talks and writes film documents in the film language; agents get the language in their task. File names, table column names, IDs,
status markers (`[open]`, `[proposed]`, `[fixed]`) and verdict words stay English. The docs in `co-director/` call this person **the director**.
Terms in plain language (English and German): `GLOSSARY.md`.

## Style
The process is independent of the look. The style packs are in `styles/` (`voxel`, `papercut`, `felt`, `anime1`, `anime2`, `watercolor`; kit and example scene each,
overview in `styles/README.md`). Checks in `tools/` are style-free; style-bound checks come with the style (voxel:
`VoxelModel.check_overlaps`). With `--style own` the film gets the same build script and scene helpers but no kit, and the look is
developed **before** characters and storyboard: `NEW_STYLE.md` (reference pictures, comparison sheet, sign-off).

## Short path for one-scene films
For **one scene, at most 30 seconds, without world rules** (advert, greeting, test film): `./film new-project ~/repos/<FILM> --short`.
`./film check` aborts when a second scene appears or the limit is exceeded; then the full process applies.
| Step | Result | Sign-off |
|---|---|---|
| 1 Briefing | `docs/BRIEFING.md` (below) | director |
| Own style only | test figure and comparison sheet (`NEW_STYLE.md`) | director |
| 2 Characters (only if there are any) | one picture per character (below "Character sheet") | director |
| 3 Shots | a table in `docs/story/SHOTS.md` | director |
| 4 Storyboard | sheet with one rough picture per shot (below) | director |
| 5 Build (step by step, or in one go with `/goal`, below) | `s01.py` → `check` → stills → preview → contact sheet → one blind image critic | director (preview) |
| 6 Final render | `./film final S01`, `./film assemble S01` | director |
| 7 Tidy up | `./film clean-up` shows what can go; deleted only after a yes of its own (`RENDERS.md` "Tidying up") | director |

Chats change at fixed points only (own style: briefing OK and style sign-off; storyboard OK, first preview, every second correction round at any step, after the chat was compacted, the director stops): rule in the film's
`AGENTS.md`.

Dropped: story with W/M, screenings, change log, roadmap, blocks, branches (commits on `main`).

### Character sheet in the short path
If there are characters, the director sees them after the briefing and **before** shots and storyboard.
1. The assistant builds them in `scripts/scenes/final/characters.py`, one build function per character (where the style kit has `figure()`,
   start from it or a copy of it, so that joints, expressions and walk are there), with `SHOTS` (one entry per picture, ID
   `FIG-<name>`, for variants `FIG-<name>-a` and `-b`, `dur` 1.0) and `build()`, which places the characters at least 5 m apart so that none
   shows in another's picture. The whole figure from slightly in front and to the side, face recognisable, bright calm background.
   Variants (at most two) only if the director wants them or the briefing is open.
2. `./film stills CHARACTERS`, then `./film variants renders/final_preview/stills/FIG-*.png` (sheet: `renders/sheets/sheet_variants.png`).
3. The director answers per character in the chat with "fine", "a", "b" or what is wrong. At most two fix rounds.
4. The approved sheet is kept as `docs/story/CHARACTERS.png` and is `[fixed]`. `s01.py` builds the characters with the same functions
   (`import characters`).

`characters.py` is not a scene: the short path limit, storyboard and film do not count it.

### Step by step or in one go (`/goal`)
After the OK for the storyboard the director chooses how the film is built up to the first preview. **Not yet tried on a real film:** say so.
`/goal` is a command of Claude Code (<https://code.claude.com/docs/en/goal>) and of Codex
(<https://learn.chatgpt.com/docs/long-running-work>); what follows describes Claude Code: the assistant keeps working until a stated condition is met, and
after each turn a small second model reads the chat and decides whether it is.

| | Step by step (as before, default) | In one go with `/goal` |
|---|---|---|
| For | the director can steer early; a wrong turn is noticed sooner | no "carry on" needed, the director can go away; the assistant does not stop too early |
| Against | the director has to be there and answer | the checking model reads only the chat and **sees no pictures**: it notices a missing render, not odd eyes; early mistakes get built upon, and that costs tokens |

Both end at the same point: the first preview, which the director looks at. Everything before it (briefing, characters, shots, storyboard) is
signed off already, and the final render still needs the director's OK. Never set a goal that contains a sign-off or taste ("until it looks good").

1. **Ask once**, right after the OK for the storyboard, with the points above in two or three plain sentences. No answer or unsure: step by step.
2. **Before the chat ends**, for both ways: storyboard kept as `docs/story/STORYBOARD.png`, commit, `HANDOVER.md` with the chosen way.
3. **With `/goal`** tell the director, instead of "Read HANDOVER.md and carry on.": start a new session in this folder, set the permission
   mode to **Auto** (Codex: **Approve for me**) at the input field (otherwise the assistant stops at every permission question), keep the computer awake and the app open, and
   send the command below as the first message. Only the director can send it; give it complete, as one block to copy. Its text may be in the
   film language; commands and paths stay.
4. **Stay for the first minutes** in case a permission question appears. `/goal` shows the state, `/goal clear` ends it.

```text
/goal Read HANDOVER.md and AGENTS.md, then build the film up to the first preview. The goal is met when the chat shows all of this, with the output of the commands as proof: (1) every shot in docs/story/SHOTS.md is built out in scripts/scenes/final/s01.py as in docs/story/STORYBOARD.png, without placeholders, or is listed as parked with the reason; (2) after the last change to the scene, ./film check S01 runs without an error, ./film preview S01 finished without an error and ./film stills-check S01 has no unexplained warning; (3) the contact sheet from ./film sheet S01 --frames 3 exists, the image critic has seen it once and its clear findings are fixed; (4) everything is committed, HANDOVER.md is rewritten and the report for me is in the chat. Do not change the briefing, characters, shots or storyboard, and do not run ./film final. Do not wait for answers from me: park what needs my decision and carry on with the rest. The goal also ends when a stop rule in co-director/docs/STEP_SIZES.md leaves nothing else to do and this is reported, or after 20 turns.
```

While the goal runs, the round limits and stop rules of `STEP_SIZES.md` apply unchanged ("When the director is away"). If it ends without a
preview, the assistant says what is missing; the director then carries on step by step or sends the command again. If `/goal` is not available
(e.g. hooks switched off): step by step. The full process does not use it: there the director signs off in between.

## Briefing before P0
The first step of every film, also in the short path: the assistant fills `docs/BRIEFING.md` from what the director tells freely, asks only what is
missing, marks its own assumptions "(proposal)" and writes its assessment below (short path or full process, effort, risks).
No field stays empty. After the director's OK it gets `[fixed]` with the date. P0 reads it and asks none of it again; in the short path it
replaces the idea questions. If the assessment recommends the other path than the one created, the assistant says so before P0.

## Storyboard before building
Before real building starts, the director sees one picture per shot. Required in both paths: full process after P3 (shot list), before P4;
short path after the shots, before building.
1. The assistant builds only **placeholders** in the scene files: blocks in the right size and colour per character, thing and place, the light mood
   of the scene, no details, no movement. The cameras are already the real `SHOTS` and are reused later.
2. `./film stills <SCENE>` per scene, one picture per shot; for large movement or camera travel (`cam_to`) `"stills": 2` in the `SHOTS` entry (start and end).
3. `./film storyboard` puts the sheet together: ID, picture, **what happens** and **what you hear** (columns `Action` and `Sound` in `story/SHOTS.md`).
4. First the blind image critic, then the director, who answers per ID in the chat with "fine" or what is wrong. At most two fix rounds.
5. After the OK the sheet is kept as `docs/story/STORYBOARD.png` and is `[fixed]`; later changes are handled like other changes.

The storyboard checks framing, arrangement and mood. Movement and timing are checked by the layout animatic (P4).

## Style and references (briefing fields, every film)
- **Style:** what should the film look like? Included are building blocks (voxel), paper-cut, needle felt, anime 1, anime 2 and watercolor (`styles/README.md`); any other style is built per film and costs more.
  Tell the director before they choose: anime 2 is harder than the other included styles and needs more fine-tuning (more rounds, time and tokens).
  Show before asking: `styles/overview.jpg` has one demo picture per included style.
- **References:** ask for pictures, films, games or links for style and characters; file them in `references/style/`, `references/characters/`,
  sources in `references/SOURCES.md`. If the director wants their own style, encourage them to add example pictures (not required):
  a picture says more than a description. Without own pictures, or with only a title, the assistant searches the web and offers a numbered sheet to
  choose from (`./film style fetch`, `NEW_STYLE.md` "Reference pictures").

## Phases and sign-offs
| Phase | Result | Signed off when … | Skills / agents |
|---|---|---|---|
| **P0 Idea and scope** | based on the briefing: logline, tone, length, maximum number of scenes, shots, characters, places; **audience and regular test viewer** | director: scope is feasible | grilling |
| **P1 Story** | `story/STORY.md` with numbered world rules (`W1…`) and motives/character goals (`M1…`, **visible**), plot; `story/SCENES.md` | rule checker without contradiction · critique 1 · every gap decided · **screening 1** | grilling, `film-story-critic`, `film-rule-checker` |
| **P2 Characters and places, rough** | proportions, rig, 2–3 poses, size comparison; site plan, rough build with real dimensions | sizes fit doors, stairs, props; every character fits into every place where they appear | grilling |
| **P3 Shot list and sound idea** | `story/SHOTS.md`: framing, lens, duration, content, sound, **Carries** (W/M, decision IDs, props), gaze and "face visible" per character; lens calculated from distance and framing (image width ≈ distance × 36 / focal length; close ≈ 0.4–1.8 m, medium ≈ 0.8–3.5 m), not guessed; sound sketch | critique 2 · rule checker against "Carries" · every W/M introduced before first use · time within budget | grilling, `film-story-critic`, `film-rule-checker` |
| **Storyboard** | `story/STORYBOARD.png` (above) | blind image critic · "fine" per shot · director approves | `film-image-critic` |
| **P4 Layout animatic** | see below | checks below · critique 3 · **screening 2** (silent) · director approves | `film-continuity-checker`, `film-image-critic`, `film-story-critic` |
| **P5 Pilot scene** | one scene complete, engine measurement, style choice, `docs/tech/SCENE_BUILDING.md` | director approves the final render of the scene | – |
| **P6 Detail per block** | details only where the camera looks; animation per scene | per block: `check` → stills → preview → image critique → director | `film-block`, `film-image-critic`, `film-continuity-checker` |
| **P7 Final render and picture lock** | all shots, assembled → **screening 3** → zero or more revision rounds (`REVISION.md`) | director: **picture lock** | as in revision |
| **P8 Sound, edit, titles** | effects, music, mix, titles, credits; a sound review may only change sound and edit (`SOUND.md`) | director; afterwards the question about tidying up (`RENDERS.md`) | – |

"Grilling": the assistant interviews the director, one question at a time, until the plan has no open ends.

## Checklist when writing story, scene list and shot list (P1, P3)
Before every critique round, so that the agents do not have to find gross things.
- **Order sections by time, not by strand:** parallel action in one section creates contradictions of place and time.
- **Condensing loses core beats:** after shortening to scene or shot lines, read every scene against its section in `STORY.md`.
- **Take beginning and end literally:** check the first and last shot of every section against the sentence in `STORY.md`.
- **Every action not in the source is a new claim** (rule checker and critic find them; better cut beforehand).
- **Write down props per character:** holding, grabbing, letting go across all shots (beak on the rope ↔ beak opens).
- **Take rule words literally** ("always silent" also forbids a sigh); an exception needs contrast in the picture, otherwise nobody sees it.
- **Hearing range and sight lines as numbers** from the site plan, not guessed (who has to be quiet at which distance).
- Read the column "Carries" scene by scene against the text before the rule checker runs; read the output of `./film blind` before handing it over
  (the glossary replaces too much, intention words remain).
- If the director chooses between variants, check the chosen combination for time logic afterwards.

## Screenings and order
- **Screenings of the test viewer** (procedure and recording: `REVISION.md`): screening 1 in the sign-off of P1, screening 2 in that of P4,
  screening 3 after the final render in P7. Picture lock only after screening 3 and all revision rounds.
- **Agents first, then people:** in P1, P3 and P4 always rule checker → blind critic → decide and fix gaps → only then the screening.
  The viewer's fresh eyes are the scarcest thing in the process; they should find what only a person finds.
- Exception: pull screening 1 forward as an **idea round without retelling** if the story is still open; note that the fresh eyes are used up.

## P4 layout animatic (sign-off before any detail work)
Real characters with rig in **key poses** (stepped, no in-betweens), paths at real speed, cameras from the real character keys, places in
rough form with correct dimensions, simple light and temp sound (CC0 placeholders). Starting point are the approved storyboard and its
cameras; brightness via `./film stills-check`.
For every shot (`./film check` plus stills):
- size of the main character in frame is right, face visible where the shot list demands it
- no character in a wall, furniture or another character (hulls against structure)
- paths are finished by the cut; props are in front of the character when they fall or are shown
- continuity across cuts (state of props, position, view direction)
- **readable, not just visible:** contact sheet at thumbnail size (about 240 px wide), is the action recognisable?
Only then are characters and places built in detail, and only what is in the picture.

## Lessons behind these rules (first film made with the process)
- The animatic ran with placeholders; almost all rework came from that (real characters wider, cameras invalid, space in tight rooms, pace,
  collisions). Hence P4 with real rigs.
- Motives and one world rule existed only in the backstory or were broken in the picture; only the blind critique after the final render
  showed it. Hence W numbers, the "Carries" column, rule checker and blind critique already in P1 and P3.
- Sound came at the very end although wordless sounds carry the action. Hence temp sound in P4.
