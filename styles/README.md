# Style packs

A style pack is one folder here: the code that builds a film's look, plus a small example scene. `./film new-project … --style <name>`
copies everything except `README.md`, `demo.jpg` and `s00.py` to the film's `scripts/`, and `s00.py` to `scripts/scenes/final/s00.py`.

![One demo picture per style: blocks, paper-cut, needle felt](overview.jpg)

| Style | Looks like | Use it for | Good to know |
|---|---|---|---|
| [`voxel`](voxel/README.md) | toy blocks | characters, props and places; the recommended first film (default) | the most developed pack, with its own checks |
| [`papercut`](papercut/README.md) | flat sheets of coloured paper | storybook pictures, silhouettes, night moods | side view only; the fastest to render |
| [`felt`](felt/README.md) | needle-felted wool | cosy small worlds, soft characters | fibres cost render time |

`papercut` and `felt` have each been used for one short test film only. With `--style own` a film gets no kit and builds its own look, following `docs/NEW_STYLE.md`.

## Adding a style
Develop the look first (`docs/NEW_STYLE.md`), then pack it.
Kit module(s) without anything about one particular film, `s00.py`, `README.md`. The folder name is the style name (lower case).

**The shared format** (`felt` is the first pack that follows it; `voxel` and `papercut` do not yet):
| The pack brings | As |
|---|---|
| a character ready to use and to copy | `figure(name, pos, …)` returning a `Figure` (`scripts/figure.py`): joints `body`, `head`, `arm_l`, `arm_r`, `leg_l`, `leg_r`; expressions neutral, happy, sad, surprised; `turn`, `walk`, `face`, `pose` |
| a set with the light that suits the style | `stage("day"\|"evening"\|"night")`, plus simple props such as `tree(pos)` |
| colours | `"#rrggbb"` as on screen, everywhere (`scene_helpers.linear` converts) |
| the shared test scene | `s00.py` as in `felt`: walk in beside a tree, four expressions; only the kit import differs. `SHOTS` must be a literal list (numbers and texts only, no names, no calculations, no `**`): `./film check` reads it without running the file and otherwise stops for every scene of the film |
| short rules | in `README.md`, "What makes … read well": light, faces, what spoils the look |

A plain set is enough; detailed backgrounds are built per film. Judge a new or changed pack on the test scene (stills and a short clip of
the walk) before it is merged.

Try it: `./film new-project /tmp/trial --short --lang en --style <name>`, then `./film stills S00` in the trial film.

Add a `demo.jpg` (16:9, the name of the style in a corner) and join all demo pictures into `overview.jpg`, which is shown when the director
is asked for a style (one more input and `scale` per new style):
```bash
cd styles && ffmpeg -y -i voxel/demo.jpg -i papercut/demo.jpg -i felt/demo.jpg \
  -filter_complex "[0]scale=640:-2[a];[1]scale=640:-2[b];[2]scale=640:-2[c];[a][b][c]hstack=inputs=3" -q:v 3 overview.jpg
```
