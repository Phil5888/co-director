# Style pack: paper-cut

Flat sheets of matt paper with a fine grain, lying in layers one behind the other; characters are sheets hung on each other with joints.

| Part | Content |
|---|---|
| `papercut.py` | `paper` material, `sheet` (rounded outline with pivot, holes, parent), `turn` a joint, `glow` (moon, window), `fog` with `drift`, `grass` |
| `s00.py` | example scene: a jointed paper bird on a hill at night |

- The picture plane is x (right) / z (up) and the camera looks towards +y. Depth comes from layers, not from turning the camera.
- Outlines are lists of `(x, z)` points in metres; `(x, z, 0)` keeps a corner sharp, all other points are rounded.
- Set `bpy.context.scene.eevee.taa_render_samples = 32` in `build()`: flat paper needs no more.
- Poses, walk cycles and the characters themselves belong to the film.
