# Layout of the `renders/` folder

Everything the film produces as pictures, videos and sound lies under `renders/` (not in git, can be rebuilt, back up with `./film backup`).
The review tool shows this folder as a tree (`REVIEW.md`), so the layout is the director's map of the film. Two rules: **one folder = one purpose**,
and **new things go into an existing folder** before a new top folder is made.

```
renders/
  scenes/            what is reviewed: one folder per scene
    S01/
      S01.mp4        latest preview of the scene (replaced by every render)
      frames/        every frame as <ID>_+<second>s_f<frame>.jpg (attach single images to comments)
      INFO.txt       source, tag, git state, time
    S03_fog/         variant to choose from (./film preview S03 fog --variant); gone after the next normal render of S03
  sheets/            contact sheets, storyboard, colour script (<name>.png + .json for the tiles)
  final_preview/     raw output of stills and previews: <SCENE>[_<TAG>].mp4 and stills/<ID>.png
  final/             the finished render: <SCENE>/####.png and <SCENE>.mp4
  cut/               the whole film in one piece (<name>_preview.mp4, timeline.csv)
  sound/             rough mix per scene (<SCENE>.wav and .csv); comments on single sounds are in sound/_review/
```
Not to be touched by hand: `_review/` (comments, "being fixed" markers, copies of commented frames) and `.running/` (Blender runs in progress).

## Rules
1. **A scene folder holds exactly one video** (plus `frames/` and `INFO.txt`). The tree and `./film review` treat it as one scene; a folder with
   several videos counts as a collection of separate videos (each file is one scene), like `final/` or an old render state.
2. **Names say what and which version:** scene `S03`, variant `S03_<TAG>`, picture `<ID>_+<second>s_f<frame>.jpg`. No spaces, no dates in names.
3. **Keep an old state by renaming the folder** to `<name>_v<N>` (e.g. `final` → `final_v1`) before rendering the next one. Never copy
   old and new next to each other under the same name.
4. **Nothing hand-made lies in `renders/`:** whatever cannot be rebuilt by a command (references, assets, audio sources) belongs outside, see
   the film's `README.md`.
5. **New folder** only for a new kind of output, named by its content in lower case (`cut`, `sound`). Say in `HANDOVER.md` what it is.
6. Variables that move a folder are in `film.conf` (`PREVIEW_DIR`, `FINAL_DIR`, `SCENE_FRAMES_DIR`, `SHEET_DIR`, `SOUND_DIR`, `RENDERS_DIR`).

Films that were made with another layout keep working: the tree shows any structure; only the rule about scene folders matters for comments.
