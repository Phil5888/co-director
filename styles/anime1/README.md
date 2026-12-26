# Style pack: anime 1

Flat colours with one hard shadow step, dark outlines and big shiny eyes. Built in 3D, looks drawn.

| Part | Content |
|---|---|
| `anime_kit.py` | ready to use: `figure` (creature with joints and four expressions, shaggy or smooth), `stage` (ground, hills, clouds and sky for day, evening, night), `tree`. Building blocks: `toon` material, `Mesh` (turned forms, tubes, balls, plates, fur tufts; `object` adds the outline), `Face` (eyes, brows, mouths; also gritted teeth, smirk, closed eyes), `Limb` (arm or leg that reaches for a point, for hands on props), `hand`, `boot`, `lettering`, `gradient_sky`, `cloud`, `star`, `stage_light` |
| `s00.py` | the test scene of all styles: a character walks in beside a tree and shows four expressions |

- Colours are written `"#rrggbb"` as they look on screen; `shadow_of` and `edge_of` make the fitting shadow and edge colour.
- A film's own character starts as a copy of `figure`: change shapes and colours, keep the joints and the expressions
  (format: `scripts/figure.py`).
- Made for EEVEE. Cycles shows the same look, but is slower and gains nothing.

**What makes anime 1 read well**
- Lamps have no effect. Light only through `stage_light(direction, tint)`: one hard shadow edge, usually from the upper left.
- The shadow colour is warmer and darker than the base colour, with a light edge on the shadow side (magenta on dark colours).
- Keep fur tufts away from eyes, brows and mouth, or the face falls apart. On dark heads use light lines for closed eyes and mouth (`line=`).
- Outlines only on characters and props; keep the background flat and without lines. In wide shots make the outline a little thicker (`line=`).
- Do not put dark characters in front of dark props.
- Vary the expressions: the same cheeky grin on everyone soon looks stiff.
- Movement in held drawings: a new pose every two or three frames, and the hit itself is always a new pose.
