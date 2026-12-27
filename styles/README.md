# Style packs

A style pack is one folder here: the code that builds a film's look, plus a small example scene. `./film new-project … --style <name>`
copies everything except `README.md`, `demo.jpg` and `s00.py` to the film's `scripts/`, and `s00.py` to `scripts/scenes/final/s00.py`.

![One demo picture per style: blocks, paper-cut, needle felt, anime 1, watercolor, anime 2](overview.jpg)

| Style | Looks like | Use it for | Good to know |
|---|---|---|---|
| [`voxel`](voxel/README.md) | toy blocks | characters, props and places; the recommended first film (default) | the most developed pack, with its own checks |
| [`papercut`](papercut/README.md) | flat sheets of coloured paper | storybook pictures, silhouettes, night moods | side view only; the fastest to render |
| [`felt`](felt/README.md) | needle-felted wool | cosy small worlds, soft characters, indoors too | brings a badger, a hedgehog and a room; fibres cost render time |
| [`anime1`](anime1/README.md) | flat cartoon colours, one hard shadow, dark outlines, big shiny eyes | cheeky characters with strong expressions, music, action | lamps have no effect, light is one direction and one tint; made for EEVEE |
| [`anime2`](anime2/README.md) | hand-drawn fight anime: strong colours, hard shadows, ink contour, painted sky | duels, action, auras and energy beams | **harder than the others, needs more fine-tuning** (poses, faces, effects); not the best first film; muscular adult figures only; made for EEVEE, about 20 s to build each figure |
| [`watercolor`](watercolor/README.md) | soft washes, thin brown ink line, paper with an uneven border | quiet picture-book stories, children, animals, landscapes, a lake, warm evenings | brings a child, a sitting fisherman and a pelican; EEVEE only; always render with `--res 100` |

`papercut`, `anime1` and `anime2` have each been used for one short film only, `watercolor` for two, `felt` for three. The anime styles are numbered because more can follow
(`anime3`, …). With `--style own` a film gets no kit and builds its own look, following `docs/NEW_STYLE.md`.

## Adding a style
Develop the look first (`docs/NEW_STYLE.md`), then pack it.
Kit module(s) without anything about one particular film, `s00.py`, `README.md`. The folder name is the style name (lower case).

**The shared format** of all packs:
| The pack brings | As |
|---|---|
| a character ready to use and to copy | `figure(name, pos, …)` returning a `Figure` (`scripts/figure.py`): joints `body`, `head`, `arm_l`, `arm_r`, `leg_l`, `leg_r`; expressions neutral, happy, sad, surprised; `turn`, `walk`, `face`, `pose`, also sideways (`head_turn`, `head_tilt`, `arm_r_tilt`; not in `papercut`), and `carry` / `release` (not yet in `anime2` and `watercolor`) |
| a set with the light that suits the style | `stage("day"\|"evening"\|"night")`, plus simple props such as `tree(pos)` |
| colours | `"#rrggbb"` as on screen, everywhere (`scene_helpers.linear` converts) |
| the shared test scene | `s00.py` like the other packs: walk in beside a tree, four expressions; only the kit import differs. `SHOTS` must be a literal list (numbers and texts only, no names, no calculations, no `**`): `./film` reads it without running the file and otherwise stops (`check`, `storyboard`, the contact sheets) |
| short rules | in `README.md`, "What makes … read well": light, faces, what spoils the look |

A plain set is enough; detailed backgrounds are built per film. Judge a new or changed pack on the test scene (stills and a short clip of
the walk) before it is merged.

Try it: `./film new-project /tmp/trial --short --lang en --style <name>`, then `./film stills S00` in the trial film.

Add a `demo.jpg` (16:9, the name of the style in a corner) and join all demo pictures into `overview.jpg`, which is shown when the director
is asked for a style (two per row; per new style one more input, `scale` and place in `layout`):
```bash
cd styles && ffmpeg -y -i voxel/demo.jpg -i papercut/demo.jpg -i felt/demo.jpg -i anime1/demo.jpg \
  -i watercolor/demo.jpg -i anime2/demo.jpg \
  -filter_complex "[0]scale=960:540[a];[1]scale=960:540[b];[2]scale=960:540[c];[3]scale=960:540[d];[4]scale=960:540[e];[5]scale=960:540[f];[a][b][c][d][e][f]xstack=inputs=6:layout=0_0|960_0|0_540|960_540|0_1080|960_1080:fill=0x2b2b2b" \
  -q:v 3 overview.jpg
```
