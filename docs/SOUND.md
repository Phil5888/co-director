# Sound and edit (phase P8)

What applies to one film only (sounds, places, rules of its world, decisions) goes into its `docs/AUDIO_PLAN.md` and `docs/sound/`.

## Tools
| Command | What |
|---|---|
| `./film lock-check` | timing lock (`TIMING_LOCK` in `film.conf`) against the shot list and the frame count of the scene videos; 1 = length changed |
| `./film cut [preview\|final]` | title + all scenes in one piece → `renders/cut/<CUT_NAME>[_preview].mp4` and `timeline.csv` (shows up in the review tool) |
| `./film where MM:SS\|ID` | film time → shot + second within it, and back |
| `./film cue-sheet [write\|check]` | **cue sheet**: checklist of every sound the film needs (time, what is on screen, sound needed) from the shot list → `docs/sound/CUE_SHEET.md`; `check` only validates |
| `./film sound-list [check\|md\|draft]` | the film's own sound list tool (`SOUND_LIST_TOOL`, not included): check, write a readable version, create a one-time draft |
| `./film sounds search\|fetch\|page\|choose\|check` | sound collection: Freesound search (CC0/CC BY only), download previews and level them, audition page A/B/C, copy the choice to `assets/audio/` with a licence line |
| `./film sound-mix [SCENE…\|film]` | rough mix from the sound list (`sound_mix.py`): per scene `renders/sound/SXX.wav` plus timing `SXX.csv`, `film` = whole film along the timeline; the review tool plays it with the video |

**Cue sheet** (`docs/sound/CUE_SHEET.md`): the plain checklist, needs no sound tools and works for every film, also the short path.
`./film cue-sheet` reads the shot list (`docs/story/SHOTS.md`, columns `ID`, `Action`, `Sound`; durations from the scene modules or, before
they exist, from its duration column) and writes one line per sound: box to tick, film time, shot, what is on screen, sound needed, and a
column for the file or a note. A sound note is split at `,` and `;` (outside brackets); a note like `-`, `none`, `silence` or `no …`, or a short
one ending in `silent` (`owl silent`), is an intended silence (no box), an empty note is missing and `./film cue-sheet check` exits with 1.
Film time comes from the cut timeline once `./film cut` has run (preview, else final; the same times as `./film where`, title included),
otherwise from the shots in order, after the title video (`TITLE_VIDEO`) if there already is one. Writing it again keeps ticks
and notes (matched by shot and sound text), so refresh it whenever the shot list changes. The sheet is a list for a person: the sound list
below (frame-exact, with levels) is what the mix reads.

**Sound list** (`docs/sound/SOUND_LIST.csv`, a single source like the shot list): one line per sound with shot, **offset in frames within the
shot**, duration, repeat, sound (key in the catalogue `SOUNDS.csv`), layer, level, fades, stereo position and `sync` (reference to a sync point
measured from the animation). Measure sync points with a script from the scene data (prop tracks, facial expressions), without Blender.
The draft is created once from the Sound column of the shot list; after that only the CSV is maintained.

**Sound collection** (`docs/sound/CANDIDATES.csv`): one line per suggestion for each sound (Freesound number, optional `start`/`length` to trim).
`fetch` downloads the preview MP3s (you need a free Freesound API key for the search), trims them and levels all to −20 LUFS so that the
louder one does not win the comparison. Key sounds get A/B/C on the audition page (`page --embed` = one file to share), the assistant picks the rest.
`choose` copies to `assets/audio/SOUND.mp3` and writes file, source and licence into `SOUNDS.csv` and `assets/audio/LICENSES.csv`
(the credits are made from it). Sites that block scripts (Pixabay, Sonniss) only through files from the director's browser.

## File formats
All files are plain CSV with a header line. Lines starting with `#` are comments in the sound list, rough mix and timeline.

| File | Columns |
|---|---|
| `docs/sound/SOUND_LIST.csv` | `line, shot, offset, duration, repeat, sound, layer, db, fade_in, fade_out, pan, sync` (offset, duration, repeat, fades in frames; `layer` = `ambience` runs for the whole shot if `duration` is empty; `pan` from -1 left to 1 right; `layer` is one of `ambience, effect, voice, music`) |
| `docs/sound/SOUNDS.csv` | `sound, layer, description, file, source, license` |
| `docs/sound/CANDIDATES.csv` | `sound, variant, source, id, name, author, license, link, duration, start, length, chosen, note` (`source` = `freesound`) |
| `docs/sound/TIMING_LOCK.csv` | `id, scene, f0, f1, frames` (`f1` = first frame of the next shot, frames counted from 1 per scene) |

Set in `film.conf`: `TIMING_LOCK`, `SOUND_LIST`, `SOUND_CATALOG` (and `SOUND_LIST_TOOL` if the film has its own list tool). Searching
Freesound needs your free API key in the environment variable `FREESOUND_KEY`; the rough mix needs numpy.

## Order: first the edit, then the sound
1. **Lock the edit (timing).** Sounds hang on single frames (24 frames per second). If a shot moves by half a second afterwards, all sounds
   behind it slide along. So freeze the timing first, then do sound.
2. **Sound effects and ambience** on the locked timing.
3. **Music** last, because it follows effects and silence (where an important sound speaks, the music is quiet).
4. **Mix and master.**

**The final render does not have to wait.** Sound depends only on the timing, not on picture quality. Work on the existing previews
(`renders/scenes/SXX/SXX.mp4`), run the final render in parallel overnight, and put the finished sound track under the final picture at the
end. Condition: after the timing lock the final render changes picture quality only, no frame counts (check with `./film lock-check`).

## Checks before anyone listens ("numbers first, ears second")
As with the picture, the assistant first checks what can be measured:
1. **Complete:** every sound note in `SHOTS.md` has a line in the sound list, every line an existing file, every file a licence line
   (CC0, CC BY, Sonniss, Pixabay, own, paid AI).
2. **Rules:** the sound rules of the film's world hold (which character is silent, where there is silence).
3. **In sync:** impact sounds are within ±1 frame of the measured event.
4. **Level:** nothing clips (peak ≤ −1 dBTP), loudness of the whole film on target (YouTube/streaming −14 LUFS, TV/festival −23 to
   −24 LUFS; measured with ffmpeg `ebur128`), no gap without any sound (except intended silence).
5. **Transitions:** ambience jumps at scene borders only when the place changes; otherwise crossfade.

Only when everything is green does the block go to the director.

## How you listen and give feedback
- **In the review tool** (`./film review`): play a scene or block, pause at the spot, write a comment. The time range is saved with it,
  the assistant finds the sound line itself (`./film comments` names it). Single sounds on the page "Listen to sounds". Then "block A done" in the
  chat, followed by a fix session.
- **Audition page:** per key sound three buttons A/B/C; choose one or write "none, rather …".
- **In pieces:** one block per round, at most 70 s, a fresh session per block.
- Listen with **headphones and laptop speakers**: what only works on headphones is lost for most viewers.

## Glossary
See `GLOSSARY.md`: ambience, foley, spotting, ducking, dB, LUFS, dBTP, mix, master, timing lock, CC0 / CC BY / NC.
