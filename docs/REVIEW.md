# Reviewing with the review tool

The director watches the film in the browser and puts comments straight onto the picture; the assistant reads them as JSON.
This replaces screenshots in the chat.

## What you have to do (for the director)
**Once at the start** (and after every restart of the computer), in your film folder `~/repos/<FILM>` **double-click "Start film.command"**.
A terminal window opens that starts the render queue (picks up new jobs itself, sends a notification after every render) and the review tool,
and opens the browser. Leave the window open; closing it or Ctrl+C ends both (a running render still finishes). If macOS asks the first
time: right-click → "Open". A second double-click only opens the browser.

Without double-click, in the terminal: `cd ~/repos/<FILM> && ./film start` (both), or separately in two windows `./film queue` and `./film review`.

**Several films at once:** `cd ~/repos/co-director && ./film review-all ~/repos/my_films` shows every film below the folders on one page (give
several folders if you like). See "All films on one page" below.

**For every scene:**
1. Click the scene on the left, play it (space bar), step through single frames with ← →.
2. Click into the picture where something is wrong, write, Enter. One comment per point.
3. Press "Mark as reviewed", also when everything is fine.
4. If there are comments: write "S01 done" in the chat. **At most 3 scenes at once.** Meanwhile you can watch the next one.

**Listening to sound (from the sound phase on):**
- If a scene has a sound track, **"♪ Sound on"** appears under the picture. You hear it while playing. Key **T** toggles it.
- Something sounds wrong? Shortly before the spot press **"Span from here"** (key **S**), keep playing, pause after the spot (space bar),
  click into the picture and write, e.g. "bell too loud". The comment then applies to the whole time span (orange in the timeline).
  Without a span it applies to that one frame.
- **"▶ Span"** on the comment plays the spot again, with half a second before and after.
- **"Listen to sounds"** at the top right opens a page with every single sound. If one is completely wrong ("sounds like metal, should be wood"),
  write below it and press Enter.
- Listen with headphones and once with the laptop speakers.

**When the notification "Render finished" arrives:**
5. Press "Reload" and open the scene marked "check". For each comment with "please check": **"Good"** if it is right,
   **"Reopen"** if not (add what is still missing with "Edit"). Then write "S01 done" again.

**If a session stops** because a comment needs a different model: it does nothing until you decide. Answer whether it should continue with
the recommended model (switch there first) or whether the simple and the hard comments are split across two sessions.

**If you go away** and the assistant should work everything in alone: see "Unattended mode".

**If something is stuck:**
| What you see | What you do |
|---|---|
| "No connection" on the page | double-click "Start film.command" |
| Comment stays on "waiting for render" | Is the queue window still open? Check: `cd ~/repos/<FILM> && ./film queue-status` |
| Notification "Render failed" | tell the assistant which scene |
| Not sure what is running or why nothing happens | tab **Jobs** |
| Scene shows purple "✎ being fixed" | a session is working on it; what it does is shown in the message line on top and on the right. Wait |
| Scene shows "✎ stale?" | marker not renewed for 3 h. If no session is working on it any more: "Remove marker" on the right |
| No notifications (macOS) | System Settings → Notifications → allow "Script Editor" |

Everything below describes how the assistant works. The tool runs only on your own computer and needs only Python.

## Review in short pieces
The assistant always recommends the next **short piece**, never "watch the whole film".
- **Rule: one scene per round**, usually 5–30 s.
- **Several scenes together** only if they follow each other directly, play in the same place and take at most 45 s together.
- **A scene over 45 s** is split at a cut and reviewed by shots ("S05-01 to S05-06 done").
- **The whole film in one piece** is for watching (pace, transitions, screenings). What you notice goes into the scene as a comment; it is
  still worked on piece by piece.
- **One piece = one fresh session:** read comments, fix them in one go, queue the render, close. The next piece starts anew with `HANDOVER.md`.
- **At most 3 pieces at once**, one session each. More does not help: the queue renders one after another.
- **Open the session only after "done"**, not in advance.
- **No pictures in the chat:** the assistant names scene, shot and frame ("S03-02, frame 102, in the review tool"). The assistant reads the comments first
  and opens at most the pictures a comment names, no whole sheets.

**Parallel sessions on one film:** each changes only the files of its scene. If a fix needs shared files (voxel kit, places, light, shot
list), exactly one session does it; the others wait and pull first. Extend `HANDOVER.md` with your own scene only, do not overwrite it.

Why: every step reads the whole conversation so far again. Long sessions with many pictures are the largest token cost.

## One round
Requirement: queue and tool are running ("Start film.command"). If not (`./film queue-status`), the assistant asks for the double-click.

1. **The assistant** builds the scene and queues it once: `./film check S03`, then `./film preview S03 --queue`.
2. **The director** watches it in the tool, comments, presses "Mark as reviewed" and writes "S03 done".
3. A fresh session starts for it (standard: **Sonnet · high**).
4. **The session** first sets the marker (`./film correction-start S03 "Reading comments"`), reads `./film comments S03` and decides whether
   it has to stop (next section). Only then does it change something.
5. **The session** fixes everything in one go, checks with `./film check` and the number gates (`LOOP.md`), commits. Then per comment
   `./film comments --implemented S03-K01 --answer "Child lifts the lantern from frame 90"`, and only then `./film preview S03 --queue`.
   If the scene is still rendering, wait for the end first. Then `./film correction-end S03`. The session is done and does not wait for the render.
6. **The director** gets the notification, presses "Reload" and sees "check" on the scene: "Good" or "Reopen" per comment. Open comments start
   a new round at step 2.

A review round needs no contact sheet and no image critic: the director checks in the tool. If a render fails, the notification says so; the
comment stays on "waiting for render". A comment is a correction of the picture. If it concerns story, shot list or other signed-off work,
`CHANGES.md` applies.

| Status | JSON | Meaning | Set by |
|---|---|---|---|
| open | `open` | to do | director |
| implemented, waiting for render | `implemented` | fix built | session (`--implemented`) |
| please check | `implemented`, render is newer | fix is visible | the page itself |
| waiting for your decision | `blocked` | question is in the comment, nobody works on it | session (`--waiting`, unattended mode only) |
| done | `done` | accepted | director ("Good") |

The top left shows "3 of 25 reviewed". The tick applies to the version you saw; after a new render it says "new" or "check".

## Stop when the model does not fit
Standard for fixes is **Sonnet · high**. The session **stops before changing anything** if even one comment needs one of these:
- a new or rebuilt set, a new shot, a newly measured character,
- a spatially difficult solution, or one where first has to be invented what should happen,
- a third attempt: `./film comments` reports "implemented twice and reopened".

If it notices only while working (two own attempts without success) it also stops, takes back the unfinished attempt and renders nothing.

**Stopping means:** `./film correction-end S03`, report and end the turn. Do not continue, not even with the simple comments, and do not switch
the model yourself. Pattern: "Stopped at S03-K02: the shed has to be rebuilt. Recommendation: **Opus · medium**. S03-K01 and K03 work with Sonnet."
It continues only after the director has switched the model or confirmed splitting into two sessions.
**Exception:** in unattended mode nothing stops; comments are sorted instead.

| Comments | Model | Effort | Examples |
|---|---|---|---|
| fixes in an existing scene (standard) | Sonnet | high | "stove too bright", "lantern just appears, the child should pick it up" |
| new ideas or spatially difficult | Opus | medium–high | "shed too cramped", "the moment is not understandable" |
| only docs, handover, queueing a render | Sonnet | low | – |

## Unattended mode: "work everything in, I'm away"
You review several scenes in a row, go away, and the assistant works in all comments meanwhile. **It starts only when you write it.**
It applies to the scenes you name (without names: all marked as reviewed with open comments) and ends when they are through or you come back.

### Before you leave (checklist for the director)
1. **Restart the tool** if it has been open since the tool itself changed: close the window, double-click "Start film.command".
2. **Queue is running:** `cd ~/repos/<FILM> && ./film queue-status` says "active" or "running job".
3. **Computer stays awake:** power connected, lid open, the app open with the setting that keeps the computer awake on.
4. **Comments finished:** "Mark as reviewed" per scene. Where the solution matters to you, write it down; otherwise the assistant decides or parks it.
5. **Trial run:** give it **one** scene first and stay until its render is in the queue. If a permission prompt appears, approve it now.
   Sessions have to run in **Auto** mode.
6. **Write the approval:** "Work everything in, I'm away. Committing and pushing to `<branch>` is fine." Without the second sentence there is
   no permission to commit and push before your sign-off.

### Flow
1. One fresh session per scene (Sonnet · high), at most 3 at once.
2. **The session** reads `./film comments S03` and sorts instead of stopping:
   - **doable** → bundle, fix, check, commit, `--implemented`, as in "One round".
   - **needs another model or a decision** (list under "Stop when the model does not fit", stop rules in `STEP_SIZES.md`, a change to signed-off
     work) → do not touch it, but:
     `./film comments --waiting S03-K02 --answer "Shed has to be rebuilt. Question: 1 m wider? Recommendation: yes, Opus · medium"`
   - **two own attempts without success** → take back your attempt, also `--waiting`.
3. If at least one comment was implemented: one `./film preview S03 --queue`. Then `./film correction-end S03` (also when everything was
   parked) and end without waiting for the render.
4. **No questions:** what would be a question becomes `--waiting`. In this mode you do not ask for model switches or wait for the OK before
   committing. If a step is refused, do not try another way; set the comment to `--waiting` with the reason.
5. **Session too long** (about 5 comments or 2 fix rounds, at the latest when context runs low): start nothing new, commit what is finished and
   set it to `--implemented`. For every open comment note the state
   (`./film comments --open S03-K04 --answer "State: camera fits, arm still missing"`), add a line under the scene in `HANDOVER.md`,
   `./film correction-end S03`, report "S03 needs a successor", close. The successor renders the whole scene at the end.
6. At the end report once, collected: finished scenes, comments waiting for a decision, failed renders. If two sessions fail for the same reason
   (queue stopped, Blender does not start), start no more.

**When you are back:** "Reload". Blue "check" as usual. Red "?" means the assistant needs you: read the question in the comment, add your answer with
"Edit", "Reopen", then tell the assistant. "Reopen" does not count as a failed attempt here.

### Same folder, several sessions
If all sessions work in the same folder and branch:
- Commit only your own files: `git commit -m "…" -- <files of the scene>`, never `git add -A` or `git commit -a`. No branch switch, no
  `git stash`, no rebase.
- Shared files are changed only by the one session named for it; the others set such comments to `--waiting`. Otherwise the queue renders a
  half-finished state.
- If Git reports `index.lock`, another session is usually working: wait a few seconds and retry. Do not delete the lock file; report it if it stays.
- Avoid commands that ask for confirmation or destroy work: `git checkout -- <file>` (use `git restore <file>` on your own files),
  `git reset --hard`, `git clean`, `git stash drop`, `git branch -D`, `git push --force`.

## Marker "being fixed"
So that the director sees that a scene is being worked on (instead of "video missing"), every fix session sets a marker per scene:

| When | Command (`cd ~/repos/<FILM> && …`) |
|---|---|
| session starts, before `./film comments` | `./film correction-start S03 "Reading comments K01–K04"` |
| new section (build, check, queue preview), at least every 2 h | `./film correction-start S03 "K02: camera S03-02 lower, checking"` (renews message and timestamp, "since" stays) |
| end: preview queued, stopped, all parked, aborted or successor needed | `./film correction-end S03` |
| overview | `./film corrections` |

The message says in one sentence what is happening. The page shows purple "✎ being fixed" on the scene, the message on top and on the right with
the start time, and refreshes every 3 s. Variants (`S03_fog`) show the marker of the scene. A marker not renewed for 3 h counts as stale.
`./film comments S03` reports an active marker first: if another session is already working on the scene, change nothing and report it.

## All films on one page
`./film review-all FOLDER…` works from the package folder and from any film. The page is the same, only the tree differs:
- **One entry per film**, the film with the newest video on top. A film is a folder with `final/` (finished videos) and/or `renders/`, also below
  `project/` or `project-<variant>/`. The entry opens the finished videos; the film's other folders hang below it.
- The same film in several folders (git worktrees) is **one** entry; identical copies of the finished videos are shown once.
- Page ↓ after the last video of a film goes on to the next film. Finished videos play with their own sound (key T).
- **Comments stay with the film:** in `_review/` beside the video, e.g. `final/_review/<video>.json`, with a picture of the commented frame (if ffmpeg is installed).
- The tab "Jobs" lists the jobs of all films. "Being fixed" markers are only shown in the review of a single film.

**For the session that fixes the film** (`./film comments` reads only `renders/`, so finished videos need this command):
`cd ~/repos/co-director && ./film comments-all ~/repos/my_films --film <FILM>`, afterwards the same with `--implemented ID --answer "…"`
(also `--waiting`, `--done`, `--open`). Overwrite the finished video under the same name; then the comment turns to "check".

## What the page shows
- **A tree of all files** on the left: the film's `renders/` folder with every subfolder and file (layout: `RENDERS.md`). The arrow opens or
  closes a folder, a click on the name shows the scene, video or picture; a scene folder (video + `frames/`) is one scene, a click on a frame file
  opens that frame. The page always opens the folders down to the scene you are looking at and remembers which ones were open. The numbers
  next to the names are the same as before (open comments, "check", "?" waiting for you, "new", ✓ reviewed); a closed folder adds up everything inside it
  ("0/25 ✓" = reviewed scenes). Every entry shows when it was written (today only the time; the full date on hover), and the line under the picture says when the scene was rendered. Files the page cannot show (`.md`, `.csv`, sound) are listed in grey. A folder with very many files shows the first 400 and a button for the rest.
  "All scenes back to back", Page ↑ ↓ and "Compare with …" work within the folder of the scene you opened.
- **Timeline with shot names:** the lines in the bar under the picture are the cuts; each shot is named at its start with its ID from the shot list
  (`S01-03`), the shot you are in is highlighted, a click on a name jumps to the start of the shot. If shots are too short for their names, the
  names that do not fit are left out (the line still shows its name when you hover). This needs the single frames of the scene (`frames/`); a
  scene with only a video has no cuts to name. With the ID the director can ask in the chat: "S01-03: why is the figure not in the picture?"
- **Tab "Jobs"** (top left; the number is what is running): everything going on right now, one card each: the job of the render queue (progress, time
  left, **log** on a click), Blender runs that were started outside of the queue, **sessions fixing a scene** (the markers below), what is waiting in the
  queue, and the last 15 finished jobs (failed ones in red, **Log** shows the end of the output). A click on the status bar under the tabs opens it as well.
  The page refreshes every 3 s.
- **From the sheet to the frame:** clicking a tile opens shot and frame in the scene; comment there; "To sheet" goes back. Shift + click comments
  the sheet itself. If the sheet shows an older version, the page says so.
- **Every folder under `renders/`** can be reviewed and commented on; `./film comments` finds everything under `renders/`. A folder outside
  `renders/`: `cd ~/repos/<FILM> && ./film review FOLDER`; it then appears as a second root of the tree.
- **Compare with …:** another version of the same scene runs in sync on the left. You comment on the right, in the current one.
- **Sound:** if the sound folder has a file with the name of the video (`S01.mp4` ↔ `renders/sound/S01.wav`, from `./film sound-mix`), it plays
  in sync; also for the whole film in the folder `cut` (`./film sound-mix film`). Comments can carry a **time span** (`span`);
  `./film comments` then names the lines of the rough mix inside it. The page **"Listen to sounds"** (`/sounds`) shows every sound of the
  catalogue that has a file; comments there are named after the sound and stored in `renders/sound/_review/`.
- **Not visible:** text files (`.md`, `.csv`) and EXR images.

## Folders (change in `film.conf`)
| What | Default | Variable |
|---|---|---|
| scene folders (video, `frames/`) | `renders/scenes/` | `SCENE_FRAMES_DIR` |
| contact sheets and colour script | `renders/sheets/` | `SHEET_DIR` |
| parent of all renders | `renders/` | `RENDERS_DIR` |
| sound tracks (rough mix) and sound comments | `renders/sound/` | `SOUND_DIR` |
| sound catalogue and sound list (page "Listen to sounds") | – | `SOUND_CATALOG`, `SOUND_LIST` |

Comments are in the folder concerned under `_review/<scene>.json`, the commented picture as a copy under `_review/frames/`, markers under
`_review/correction/<scene>.json` in the scene folder. A new render replaces only the scene folder, the comments stay. `renders/` is not in git;
back it up with `./film backup`.

## Format
One file per scene: `scene`, `next` (next number), `reviewed` (reviewed version or empty), `comments` with:
`id` (S03-K01) · `status` (`open`/`implemented`/`blocked`/`done`) · `implemented_at`, `misses` (how often reopened) · `text` · `shot`,
`shot_time_s` · `frame`, `time_s` · `x`, `y` (percent from top left) · `image`, `snapshot` · `version` (timestamp of the render) ·
`created`, `changed` · `answer` · optional `span` (`from_frame`, `to_frame`, `from_s`, `to_s`).
Do not edit by hand while the page is open; `./film comments` locks properly.
