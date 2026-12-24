# Style pack: fur animals

Animals with a smooth body, a skeleton, real fur that stays on the body in every movement, glossy eyes with lids, curved ears and whiskers.

| Part | Content |
|---|---|
| `furkit.py` | basic shapes `Ellipsoid` and `Cone`, `Animal` (`skeleton`, `body`, `fur`, `sphere`, `lid`, `set_lids`, `ear`, `stroke`, `strands`, `turn`), `make_material`, `eye_material`, `noise`, `smoothstep` |
| `s00.py` | example scene: a small animal turns its head |

- Animal coordinates: x forward, y to the animal's left, z up, in metres. Every basic shape belongs to a bone; the weights follow.
- Coat colour, hair length, direction and density are functions over points in rest pose.
- The body is cached in `cache/furkit/` and computed again when a shape changes.
- Judge fur with Cycles (`./film stills S01 --engine cycles`); EEVEE previews are for timing and framing.
- While trying things out, use fewer and thicker hairs.
- Do not name a hair colour attribute `color`: Cycles then renders the hair black (the kit uses `coat`).
- There is no ready-made walk or run: movement is built per film.
