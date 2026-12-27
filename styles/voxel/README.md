# Style pack: voxel

The default style: characters, props and places from coloured cubes, built by Python scripts.

| Part | Content |
|---|---|
| `voxelkit/cast.py` | ready to use: `figure` (toy animal with joints and four expressions), `stage` (meadow, hills and light for day, evening, night), `tree`; for own things: `assemble`, `draw`, `rounded_box`, `sky`, `true_colours` |
| `voxelkit/model.py` | data model (pure Python): palette, parts, `box`, `cylinder`, `blob`, variants for faces; `check_overlaps` |
| `voxelkit/mesher.py` | meshes with bevelled cube edges (the toy look) |
| `voxelkit/blender_io.py` | into Blender: static objects, movable parts, rigged characters, special materials |
| `voxelkit/posing.py` | poses without Blender (ground contact) |
| `voxelkit/blender_scene.py` | neutral stage to check a character |
| `s00.py` | the shared test scene: a character walks in beside a tree and shows the four expressions |

`./film new-project … --style voxel` (default) copies `voxelkit/` to the film's `scripts/voxelkit/`. The kit uses the style-free
`scripts/renderkit.py` for cameras and render set-up. Format of characters and the test scene, shared by all styles:
`styles/README.md`, `scripts/figure.py`.

## Own characters and sets
- **A figure of your own** (robot, alien, person): draw the parts `body`, `head`, `arm_l`, `arm_r`, `leg_l`, `leg_r` and four faces
  into a `VoxelModel`, then `kit.assemble(name, model, faces, pivots)` returns a `Figure` with the same joints, expressions, walk and
  carry as `figure()`. Details in its docstring (`voxelkit/cast.py`); `figure()` itself is built this way.
- **A set of your own:** call `kit.true_colours()` in `build()`, then `kit.sky(color, light, strength)` and one `scene_helpers.sun`.
  `stage()` does both. Without `true_colours()` Blender's film curve makes every colour darker and greyer.
- **Carrying:** `hero.carry(thing, frame, arms=("arm_l",))` … `hero.release(frame)` (`scripts/figure.py`).

## What makes voxel read well
- One cube size per character (about 3.6 cm for 1 m); the face sits on a grid of half cubes (`VoxelPart(..., scale=0.5)`), so that
  eyes, brows and mouth have enough pixels for four expressions.
- Faces are small pictures: large dark eyes with one white cube, brows that change their slant, a mouth that changes its shape.
- A big head (almost half of the height) and a light muzzle make a friendly face that still reads in wide shots.
- Grounds and hills stay calm (little colour noise, `jitter` 0.02), so that they do not compete with the characters.

**Style-bound checks** live here (`VoxelModel.check_overlaps`); the checks in `tools/` are style-free. Other packs: `styles/README.md`.
