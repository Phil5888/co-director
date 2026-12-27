# Style pack: paper-cut

Flat sheets of matt paper with a fine grain, lying in layers one behind the other; characters are sheets hung on each other with joints.

| Part | Content |
|---|---|
| `papercut.py` | ready to use: `figure` (paper animal with joints and four expressions, seen from the side), `stage` (sky with sun or moon, hill, ground for day, evening, night), `tree`. Building blocks: `paper` material, `sheet` (rounded outline with pivot, holes, parent), `disc` and `stroke` (outlines of circles and drawn lines), `turn` a joint, `glow` (moon, window), `fog` with `drift`, `grass` |
| `s00.py` | the shared test scene: a character walks in beside a tree and shows the four expressions |

- Format of characters and the test scene, shared by all styles: `styles/README.md`, `scripts/figure.py`.
- The picture plane is x (right) / z (up) and the camera looks towards +y. Depth comes from layers, not from turning the camera.
- Outlines are lists of `(x, z)` points in metres; `(x, z, 0)` keeps a corner sharp, all other points are rounded.

## What makes paper-cut read well
- Characters are drawn in profile. `turn(90)` faces right, `turn(-90)` mirrors to the left; `turn(0)` keeps the side they had.
- Colours stay as written: `stage` switches the view transform to "Standard". With own sets do the same, and keep sky light plus
  sun at about 1 on a sheet, otherwise light colours burn out.
- Faces are cut shapes a few millimetres in front of the head. Eyes and mouth must be large and dark; thin lines vanish in wide shots.
- Keep the far layers well back (3 m or more) and the sun soft, so that the shadows of figures and trees do not show on them as
  grey second shapes. A sheet that hangs in the sky (sun, cloud) gets `visible_shadow = False`.
- Every layer needs its own depth (`layer`); two sheets on the same layer that overlap flicker or turn black.
