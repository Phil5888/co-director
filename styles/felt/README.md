# Style pack: needle felt

Soft shapes melted into one body, covered with real wool fibres; small worlds that look hand-made.

| Part | Content |
|---|---|
| `feltkit.py` | ready to use: `figure` (felt animal with joints and four expressions), `stage` (ground, backdrop and light for day, evening, night), `tree`. Building blocks: `merged` (soft bodies from ellipsoids and tubes), `fibres` (wool), `spines` (spikes, leaves), `soft_box`, `lathe` (round things), `front_point` (place eyes and mouths on a surface), felt and button materials |
| `cast.py` | characters that act: `badger` (with or without an apron), `hedgehog` (small, with spines), and `animal` for your own (colours, muzzle, ears, size, apron). They have eyes with a gaze (`look`), blink and breathe (`live`), three more expressions (`beaming`, `sly`, `touched`), and arms that reach for a point (`reach`, `lower`) and hold things there (`carry`) |
| `room.py` | an interior: `room` (floor, walls, window, light for day, evening, night), `table`, `cupboard`, `shelf`, `oven`, `bunting`, and `jar`, `bowl`, `plate`, `cake`, `cherry` |
| `s00.py` | the test scene of all styles: a character walks in beside a tree and shows four expressions |

- Colours are written `"#rrggbb"` as they look on screen. On a part they are a function `color(points, normals)` (`fk.flat("#b8402f")`
  for one colour), so mesh and fibres always match.
- Which character? `cast.animal` for everything with acting: gaze, hands on props, several animals. `figure` for a simple one with button eyes.
  If options are not enough, copy one of them: change shapes and colours, keep the joints and the expressions (format: `scripts/figure.py`).
- `lathe`, `soft_box` and `ellipsoid` write their place into the mesh. A thing that moves is built around (0, 0, 0) with `parent=fk.empty(name, pos)`;
  then move the empty.
- Build joints with `fk.empty` and move those, not the meshes.

**What makes felt read well**
- A low warm sun with a wide soft edge and a bright backdrop (`stage`); dull light turns wool muddy.
- Keep fibres off eyes, mouth and brows, and short on the muzzle, or the face disappears.
- Faces are few, large, dark shapes: button eyes, a thread for brows and mouth, a flat piece of felt for an open mouth.
- Painted rosy cheeks in the wool colour, not as separate parts.
- Button eyes disappear on dark fur, and nobody can see where they look. On dark fur take the eyes of `cast.py` and a light `brow`.
- The gaze tells the story: first the eyes (`look`), a few frames later the head (`head_turn`), then the arm.
- Small characters need a pale face or a clear patch, or they turn into a ball of wool in a wide shot.
- Strong orange turns salmon and white turns grey on screen. Write orange darker and redder than you want it; `room` raises the exposure for the whites.
- Fibres cost render time: use fewer (`wool=0.3`) while trying things out. `--samples 32` halves the time and looks the same.
- A little background blur makes the world look small: `"fstop": 2.0` in a `SHOTS` entry (smaller number = more blur).

**Indoors:** a badger takes the cherry off his cake, a hedgehog watches
```python
room.room("day")
room.table((0, 0, 0), runner="#f3ead6")
pie = room.cake((0.1, 0, 0.36))
top = (0.1, 0, 0.36 + pie["top"])
berry = room.cherry(top)
baker, thief = cast.badger("Baker", (0, 0.45, 0)), cast.hedgehog("Thief", (0.95, -0.1, 0))
thief.turn(-60, 1)
baker.look(h.frame_at(0.8), right=0.4, up=-0.8)
baker.pose(h.frame_at(1), head=10, head_turn=12)
baker.reach("arm_r", h.frame_at(1.5), top)                      # the paw goes to the cherry ...
baker.carry(berry, h.frame_at(1.5))                             # ... holds it ...
baker.reach("arm_r", h.frame_at(2.3), (0.4, 0.2, 0.75))         # ... and lifts it
thief.face("beaming", h.frame_at(2))
for hero in (baker, thief):
    hero.live(1, h.frame_at(4))
```
