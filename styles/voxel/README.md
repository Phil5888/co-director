# Style pack: voxel

The one style that is included: characters, props and places from coloured cubes, built by Python scripts.

| Part | Content |
|---|---|
| `voxelkit/model.py` | data model (pure Python): palette, parts, `box`, `cylinder`, `blob`, variants for faces; `check_overlaps` |
| `voxelkit/mesher.py` | meshes with bevelled cube edges (the toy look) |
| `voxelkit/blender_io.py` | into Blender: static objects, movable parts, rigged characters, special materials |
| `voxelkit/posing.py` | poses without Blender (ground contact) |
| `voxelkit/blender_scene.py` | neutral stage to check a character |
| `s00.py` | example scene (copied to `scripts/scenes/final/s00.py`) |

`./film new-project … --style voxel` (default) copies `voxelkit/` to the film's `scripts/voxelkit/`. The kit uses the style-free
`scripts/renderkit.py` for cameras and render set-up.

**Style-bound checks** live here (`VoxelModel.check_overlaps`); the checks in `tools/` are style-free. Further style packs follow once a
second film has been made with the process.
