# Style pack: anime 1

Flat colours with one hard shadow step, dark outlines and big shiny eyes. Built in 3D, looks drawn.

| Part | Content |
|---|---|
| `anime_kit.py` | ready to use: `figure` (creature with joints and four expressions, shaggy or smooth; with `reach=True` its arms have elbows and can hold things), `stage` (ground, hills, clouds and sky for day, evening, night), `tree`. Building blocks: `toon` material, `Mesh` (turned forms, tubes, balls, plates, fur tufts; `object` adds the outline), `Face` (eyes, brows, mouths; also gritted teeth, smirk, closed eyes), `Arm` (the reaching arm of `figure`, also for your own characters), `Limb` (arm or leg that reaches for a point), `hand`, `boot`, `lettering`, `gradient_sky`, `cloud`, `star`, `stage_light` |
| `s00.py` | the test scene of all styles: a character walks in beside a tree and shows four expressions |

- Colours are written `"#rrggbb"` as they look on screen; `shadow_of` and `edge_of` make the fitting shadow and edge colour.
- A film's own character starts as a copy of `figure`: change shapes and colours, keep the joints and the expressions
  (format: `scripts/figure.py`).
- Hands on props: `hero = kit.figure("Hero", reach=True)`, then `hero.arms["r"].hold(cup)`, `.reach(frame, (x, y, z), tilt=…)`,
  `.release(frame)` and at the end `.bake(last_frame)`. Without a target the arm swings along with `walk` and `face`.
- `lettering` uses Marker Felt on the Mac and the next bold font it finds elsewhere. For the same letters on every computer pass `font=` with a
  font file from the film folder.
- Made for EEVEE. `setup_look` (called by `stage`) switches lamp shadows off and lowers the samples, because the flat look needs neither. Cycles shows the same look, but is slower and gains nothing.

**What makes anime 1 read well**
- Heads get `toon(…, step=FACE_STEP)`: the shadow edge stays at the rim of the face. With the normal step it cuts across an eye when the head turns.
- Do not turn faces much further than 50° away from the camera: they are drawn flat on the front, and in profile the eyes look stuck on.
- Lamps have no effect. Light only through `stage_light(direction, tint)`: one hard shadow edge, usually from the upper left.
- The shadow colour is warmer and darker than the base colour, with a light edge on the shadow side (magenta on dark colours).
- Keep fur tufts away from eyes, brows and mouth, or the face falls apart. On dark heads use light lines for closed eyes and mouth (`line=`).
- Outlines only on characters and props; keep the background flat and without lines. In wide shots make the outline a little thicker (`line=`).
- Do not put dark characters in front of dark props.
- Vary the expressions: the same cheeky grin on everyone soon looks stiff.
- Movement in held drawings: a new pose every two or three frames, and the hit itself is always a new pose.
