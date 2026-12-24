# Scene building (skeleton; fill in during phase 3 with the pilot scene)

Status: draft.

## Structure
| Part | File | Needs Blender? | Job |
|---|---|---|---|
| Shots | `SHOTS` in `scripts/scenes/final/sNN.py` | no | **single source** for camera, lens and duration per shot (optional camera travel `cam_to` and background blur `fstop`, `focus`), as a literal list; `./film` generates `renders/shots.csv` from it |
| Scene | `scripts/scenes/final/sNN.py` | yes | `build()`: everything in the scene (characters, props, light, world); example `s00.py` |
| Build and render | `scripts/scenes/final/build.py` | yes | calls `build()`, sets cameras with timeline markers, stills, preview, final render |
| Pre-check | `co-director/tools/precheck.py` | no | face to camera, line of sight, hidden prop (data: one `data/scenes/<SCENE>.json` per scene) |
| Scene check | `scripts/tools/scene_check.py` | no (write per film) | frame area, ground contact, head turn, prop vs. character, character vs. fixed parts |
| Dry run | `scripts/tools/dryrun_final.py` | no (write per film) | build.py with stand-ins for `bpy`, `mathutils`, `bmesh` |
| Brightness | `co-director/tools/stills_check.py` | no | warns about too dark/too bright/too flat |
| Contact sheet | `co-director/tools/contact_sheet.py` | no | one picture per shot, or variants side by side |

## Commands
Everything through the wrapper. `./film help` lists them; every call prints the full command.
```bash
cd ~/repos/MY_FILM
./film check S01          # precheck + scene_check + dry run
./film stills S01         # one still per shot
./film stills S01 --variants a,b,c   # needs a build script that handles --variants
./film stills-check S01   # brightness
./film preview S01 v1     # 50 % preview
./film sheet S01          # contact sheet from the preview
./film final S01 --shots S01-02 --overwrite
./film assemble S01
./film backup
```

## Checklist before the first preview of a scene
- [ ] Shot list: gaze/face, prop position and room size answered per shot
- [ ] `./film check` without errors (face angle ≤ 50°, line of sight to the head free, prop not hidden)
- [ ] Dressing complete (no empty frames, blockout surfaces, placeholders)
- [ ] Light of the scene set (interiors: the test light is usually too dark for the film)
- [ ] Heads/movements: duration as in the animatic, not shorter
- [ ] Size of the characters in frame measured (real characters are wider than placeholders)

## Flow per scene
1. Check camera positions and places for real characters.
2. Write `sXX.py`, `./film check` without errors.
3. `./film stills`, `./film stills-check`, judge the contact sheet; corrections as variants.
4. `./film preview`, contact sheet, sign-off by the director.
5. Final render only when all scenes are signed off (one engine for the whole film).

## Lessons
Collected in `docs/LESSONS.md`. Here only what concerns the structure itself.
