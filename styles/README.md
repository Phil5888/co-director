# Style packs

A style pack is one folder here: the code that builds a film's look, plus a small example scene. `./film new-project … --style <name>`
copies everything except `README.md` and `s00.py` to the film's `scripts/`, and `s00.py` to `scripts/scenes/final/s00.py`.

| Style | Looks like | Use it for | Good to know |
|---|---|---|---|
| [`voxel`](voxel/README.md) | toy blocks | characters, props and places; the recommended first film (default) | the most developed pack, with its own checks |
| [`papercut`](papercut/README.md) | flat sheets of coloured paper | storybook pictures, silhouettes, night moods | side view only; the fastest to render |
| [`felt`](felt/README.md) | needle-felted wool | cosy small worlds, soft characters | fibres cost render time |
| [`fur`](fur/README.md) | animals with real fur | animals that move with a skeleton | the most demanding; best with Cycles |

`papercut`, `felt` and `fur` have each been used for one short test film only. With `--style own` a film gets no kit and builds its own look.

## Adding a style
Kit module(s) without anything about one particular film, `s00.py` (two shots, shows the kit), `README.md`. The folder name is the style
name (lower case). Try it: `./film new-project /tmp/trial --short --lang en --style <name>`, then `./film stills S00` in the trial film.
