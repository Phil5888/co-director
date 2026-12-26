# Style pack: voxel

The default style: characters, props and places from coloured cubes, built by Python scripts.

| Part | Content |
|---|---|
| `voxelkit/cast.py` | ready to use: `figure` (toy animal with joints and four expressions), `stage` (meadow, hills and light for day, evening, night), `tree` |
| `voxelkit/model.py` | data model (pure Python): palette, parts, `box`, `cylinder`, `blob`, variants for faces; `check_overlaps` |
| `voxelkit/mesher.py` | meshes with bevelled cube edges (the toy look) |
| `voxelkit/blender_io.py` | into Blender: static objects, movable parts, rigged characters, special materials |
| `voxelkit/posing.py` | poses without Blender (ground contact) |
| `voxelkit/blender_scene.py` | neutral stage to check a character |
| `s00.py` | the shared test scene: a character walks in beside a tree and shows the four expressions |

`./film new-project … --style voxel` (default) copies `voxelkit/` to the film's `scripts/voxelkit/`. The kit uses the style-free
`scripts/renderkit.py` for cameras and render set-up. Format of characters and the test scene, shared by all styles:
`styles/README.md`, `scripts/figure.py`.

## What makes voxel read well
- One cube size per character (about 3.6 cm for 1 m); the face sits on a grid of half cubes (`VoxelPart(..., scale=0.5)`), so that
  eyes, brows and mouth have enough pixels for four expressions.
- Faces are small pictures: large dark eyes with one white cube, brows that change their slant, a mouth that changes its shape.
- A big head (almost half of the height) and a light muzzle make a friendly face that still reads in wide shots.
- Grounds and hills stay calm (little colour noise, `jitter` 0.02), so that they do not compete with the characters.

**Style-bound checks** live here (`VoxelModel.check_overlaps`); the checks in `tools/` are style-free. Other packs: `styles/README.md`.
