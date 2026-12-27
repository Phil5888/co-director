# Style pack: anime 2

Hand-drawn fight anime: strong flat colours, hard shadows, thick ink contour, painted sky, flaming auras and energy beams. Built in 3D, looks drawn.

**Harder than the other styles:** poses, faces and effects need more fine-tuning, so plan more rounds of corrections. For a first film another
style is easier. Start with few shots and few figures, and check stills of every pose before rendering movement.

| Part | Content |
|---|---|
| `animekit/cast.py` | ready to use: `figure` (fighter with joints, knees and ankles, expressions, walk), `stage` (rocky desert, painted sky and light for day, evening, night), `tree`, `aura` |
| `animekit/outfits.py`, `hair.py` | the two builds `jacket` (tall, sleeveless jacket, wide trousers) and `armour` (short, chest armour, boots), colours in `JACKET` / `ARMOUR`; hairdos `short`, `mane`, `crest` |
| `animekit/body.py`, `head.py`, `moods.py`, `stage.py` | building blocks: muscles, hands, loose cloth with drawn folds; skull, face, ears; the expressions; `mesa`, `dust`, `painted_sky` |
| `toonkit.py` | materials (`drawn`, `toon`, `painted`, `flat`), contour, drawn-on shapes, `Rig` (skeleton, poses by direction) |
| `motionkit.py`, `energykit.py` | held drawings, flip books and camera with shake; aura, `comet`, `beam`, `ball` (with `spikes=` an impact flash), `bolt` |
| `s00.py` | the test scene of all styles: a character walks in beside a tree and shows four expressions |

```python
from scripts.animekit import cast as kit
kit.stage("day")
hero = kit.figure("Hero", pos=(-1, 0, 0), colors={"jacket": ("#3a6fb0", "#142a52")})      # (light, shadow); build="armour", hair="mane"
hero.turn(90, 1); hero.walk(1, 40, to=(0, 0, 0)); hero.turn(0, 46); hero.face("shout", 60)
kit.aura(hero, eye=(0, -4, 0.7), start=60, end=96)                                         # eye = position of the camera in this shot
```

- Expressions: neutral, happy, sad, surprised as in every style, and for a fight `grim`, `teeth`, `shout`.
- Fighting poses: `hero.rig.pose({"armR": (-0.7, -0.4, -0.5), …}, root=…, turn=…, frame=…)` gives every bone the direction it points to; `BONES` in
  `body.py` lists them. L/R there are the figure's own left and right. For movement between poses use `act` in `motionkit.py`. Use either
  `rig.pose` or `turn`/`walk`/`pose` for a figure within one shot, not both.
- Figures are 1 m tall like in the other styles. For scenes built with `energykit.py` directly take life size: `figure(..., height=1.86)`.
- A film's own character: other colours and hairdo first, then a copy of `jacket_build` or `armour_build` with changed shapes. Scars, beards and
  face paint go into `marks` in `head.py`. Only muscular adults are included; children, women and animals need a new build.
- Made for EEVEE. Building a figure takes about 20 seconds, a picture 1 to 4 seconds.

**What makes anime 2 read well**
- The light sits in the materials: shadows are set by hand, the sun always comes from the upper left and never moves. Lamps change nothing on the
  figures. Evening and night are another sky and a tint.
- Few, large shadow shapes with a hard edge. Many small ones read as dirt, soft gradients and gloss give the 3D away.
- Faces from the front or slightly from the side, camera a little above eye level. The mouth of `shout` is drawn slanted for the side it is seen from (`near` in `head.py`).
- Strong poses and hard cuts instead of long movement: hold a drawing for two frames, shake the camera on a hit, show a flash for a few frames.
- Keep auras behind the figure and flashes behind the fists, or they wash out the faces. Red in front of blue sky turns slightly violet.
- Clothes need colours that stand out from the ochre ground. In wide shots make the contour thicker (`LINE` in `toonkit.py`), or it disappears.
- Take over the way of drawing only: own characters, no names, costumes, signs or attacks from an existing series.
