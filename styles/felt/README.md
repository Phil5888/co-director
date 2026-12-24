# Style pack: needle felt

Soft shapes melted into one body, covered with real wool fibres; small worlds that look hand-made.

| Part | Content |
|---|---|
| `feltkit.py` | `merged` (soft bodies from ellipsoids and tubes), `fibres` (wool), `spines` (spikes, leaves), `soft_box`, `lathe` (round things), `front_point` (place eyes and mouths on a surface), felt and button materials |
| `s00.py` | example scene: a felt chick hops next to a felt mushroom |

- Colour is a function `color(points, normals)` (`fk.flat(rgb)` for one colour), so mesh and fibres always match.
- Build joints with `fk.empty` and move those, not the meshes.
- Fibres cost render time: use fewer while trying things out.
- A little depth of field makes the world look small; the standard build script has none, a film adds it in its `build.py`.
