# Style pack: needle felt

Soft shapes melted into one body, covered with real wool fibres; small worlds that look hand-made.

| Part | Content |
|---|---|
| `feltkit.py` | ready to use: `figure` (felt animal with joints and four expressions), `stage` (ground, backdrop and light for day, evening, night), `tree`. Building blocks: `merged` (soft bodies from ellipsoids and tubes), `fibres` (wool), `spines` (spikes, leaves), `soft_box`, `lathe` (round things), `front_point` (place eyes and mouths on a surface), felt and button materials |
| `s00.py` | the test scene of all styles: a character walks in beside a tree and shows four expressions |

- Colours are written `"#rrggbb"` as they look on screen. On a part they are a function `color(points, normals)` (`fk.flat("#b8402f")`
  for one colour), so mesh and fibres always match.
- A film's own character starts as a copy of `figure`: change shapes and colours, keep the joints and the expressions
  (format: `scripts/figure.py`).
- Build joints with `fk.empty` and move those, not the meshes.

**What makes felt read well**
- A low warm sun with a wide soft edge and a bright backdrop (`stage`); dull light turns wool muddy.
- Keep fibres off eyes, mouth and brows, and short on the muzzle, or the face disappears.
- Faces are few, large, dark shapes: button eyes, a thread for brows and mouth, a flat piece of felt for an open mouth.
- Painted rosy cheeks in the wool colour, not as separate parts.
- Fibres cost render time: use fewer while trying things out.
- A little background blur makes the world look small: `"fstop": 2.0` in a `SHOTS` entry (smaller number = more blur).
