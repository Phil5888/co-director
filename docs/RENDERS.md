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

## Tidying up
Almost all the space goes into single frames and into working copies nobody needs any more. Three habits keep that small.

**1. After the approval of the finished film: ask.** When the director has approved the final version (short path: the final render; full process:
the end of P8), the assistant runs `./film clean-up`, shows what would go and how much space it frees, and asks once whether to delete it.
**The approval of the film is not a yes to deleting.** Say what it means: later corrections need a new render, and deleted files are not in the recycle bin.
- Clear yes: `./film clean-up --delete CODE`, with the code from the list. It stands for exactly that list; if anything has changed since, the
  tool refuses, and the new list is shown and asked about again.
- No or no answer: everything stays. Do not ask again for this film before the weekly look (below).
- Offered are single frames whose finished video is complete, newer and of the same size, and leftovers (`.blend1`, caches). `--previews` adds
  previews, stills, scene folders and sheets, `--blends` the `.blend` files the build script makes again. Never offered: finished videos,
  sound, comments, references, anything the tool does not know.
- Before that the finished video should have a second copy (`./film backup`, `BACKUP_DIR`); if it has none, say so in the question.

**2. Working copies have one place.** A second folder of the same repository (to work on two things at once) is made only with
`./film working-copies --add NAME`. It lies in `<repository>-work/NAME`, beside the main folder, on the branch `feature/NAME`. Without arguments the
command lists all of them. When the work is approved and merged, call `./film working-copies --remove NAME` from the main folder, show the list and
ask as above; `--delete CODE` only after a yes. It refuses while something renders, is not committed, is neither merged nor pushed, or has frames without
a finished video. Files that exist only in the copy (finished videos, comments) are first copied into the main folder and compared; if another
file has that name there, into `<repository>-work/_kept/NAME/`. A copy made by other means (a clone of its own) is not handled: move its finished videos over by hand.

**3. Once a week a look at the size.** `./film status` adds one line when the last look is a week old and `renders/` is above 500 MB; the assistant passes it
on in one sentence. For all films at once: `./film disk-all FOLDER…` (from the package folder or any film) lists size and what can go, and deletes nothing.
Whoever wants it without asking sets up a weekly scheduled task in the Claude or ChatGPT app that runs this command on this computer and reports the list;
it must never delete.
