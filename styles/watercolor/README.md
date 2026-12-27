# Style pack: watercolor

Wet washes with pigment edges, a thin brown ink line, and paper with an uneven border. Built in 3D, looks like a painted picture book.

| Part | Content |
|---|---|
| `picturebook.py` | ready to use: `figure` (child with joints, four expressions plus asleep, walk), `stage` (meadow, hills, sky and light for day, evening, night), `tree` |
| `watercolor.py` | the paint: `wash` (lit colour), `outline` (ink line), `blob`, `tube`, `hills`, `backdrop`, `water_material`, `paper_finish`; values in `DEFAULTS` and `EVENING`, `between` mixes two of them, `variants_by_shot` changes them per shot |
| `rig.py` | soft bodies on a skeleton, for your own characters and for fine movement (`fused` melts shapes into one body, `rigid` hangs on parts, `ink` and `fur` draw pen strokes on them) |
| `cast.py` | more characters: `fisherman` (old man with beard and cap, sitting) and `pelican` (stands, flies, fills its pouch), with expressions; `reach` brings a hand to a point, `held` says where that is, so that a character can hold things; `on_twos` |
| `lake.py` | a second set: `stage` (lake with reeds, hills, sky, time of day per shot), `boat`, `bucket`, `fish`; `loft`, `lathe` and `plank` for your own things |
| `s00.py` | the test scene of all styles: a character walks in beside a tree and shows four expressions |

- **EEVEE only.** Cycles cannot shade this paint and renders it wrong.
- **Always render with `--res 100`:** `./film stills S01 --res 100`, `BUILD_ARGS="--res 100" ./film preview S01`. Paper grain and ink line
  depend on the resolution, a smaller picture looks coarser than the film.
- Colours are written `"#rrggbb"` as they look on screen. A part takes one colour or a pair (colour, shade).
- Other children come from the options of `figure`: `hairdo` (`braids`, `curls`), `outfit` (`dungarees`, `jumper`) and the colours. For
  another animal or adult, copy `pelican` or `fisherman` in `cast.py`; `child` in `picturebook.py` is the simplest example.
- The fisherman sits; he has no `walk`, and neither he nor the pelican has the shared format's `pose` (they use the bones of `rig.py`).
- `hero.turn/walk/face/pose` is the shared format (`scripts/figure.py`); `hero.rig` opens every bone (`pose`, `place`, `world`).
- Call `stage()` first in `build()`: it resets the paint values. A scene without `stage()` calls `reset()` first and `paper_finish()` and
  `variants_by_shot(SHOTS)` at the end.

**What makes watercolor read well**
- Soft, almost white light from the front and above. The time of day comes from the colour values, not from strong lamps.
- Faces: a few dark ink strokes. Keep the brows below the hairline, or the child looks angry.
- Keep feet and anything important away from the paper border: it takes about 5 % of the picture at the top and at the bottom. Fine lines disappear in wide shots.
- Calm background: hills and sky without ink line, only characters and foreground with one.
- Give clothes a colour that stands out from the meadow; green on green disappears.
- Keep one strong colour for the one thing the story is about.
- Movement on twos (a new pose every second frame) looks drawn: `cast.on_twos()` as the last line of `build()`; the camera stays smooth. If the camera follows a running character, it has
  to move on twos too, or the character jitters.
- `./film stills-check` may report "TOO BRIGHT" because of the light paper; that is fine here.

**On the lake:** a fisherman holds a fish, a pelican lands beside him
```python
lake.stage("day", shots=SHOTS)                                  # "mood": "evening" in a shot changes the time of day
boat, fish = lake.boat(), lake.fish()
man, bird = cast.fisherman(at=(-.62, 0, .24), turn=50), cast.pelican(at=(3.7, .8, 2.3), turn=-70)
for o in (man.rig, bird.rig, fish):
    o.parent = boat                                             # everything rocks with the boat
fish.location = man.held(man.reach("L", (.17, -.28, .45), 1))   # into his hand
man.face("surprised", h.frame_at(1))
bird.fly(1, h.frame_at(1.5), to=(1.04, 0, .42))                 # lands on the bow
cast.on_twos()
```
