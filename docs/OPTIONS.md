# What you can do and choose in each step

When a step starts for the first time, the assistant shows the matching section in the chat, once per film:
`./film phase <key>` (remembered in `docs/PHASES_SHOWN.txt`; `--again` shows it again, without a key you get the list).
If the film language is not English, the assistant shows it translated.
The rules behind it: `STEP_SIZES.md` and `NEW_PROJECT.md`. When something changes there, update this file.

## briefing · Briefing before the start
**You:** tell freely what you have in mind. Reference pictures, films or links help (`references/`).
**The assistant:** turns it into one page (`docs/BRIEFING.md`), asks only what is missing, and estimates effort and risks.
**You decide:** whether the page is right, and whether to take the short path (one scene, at most 30 s) or the full process.
**Options:** the assistant can search the web for references and let you pick.

## style · A style of your own
**You:** say what the film should look like (a model, or your own idea) and pick reference pictures from a numbered sheet.
**The assistant:** reads from the pictures what makes the style, builds one test figure and puts it beside the references, enlarged.
**You get:** a comparison sheet (reference, last time, now). Answer by row number, for example "2: brows too thick".
**You decide:** when the look is right. A short movement test comes before that.
**Options:** another technique, a simpler style, or an included one, if the look cannot be reached.

## p0 · Idea and scope
**You:** answer questions about logline, tone, length, number of scenes, characters, places and audience.
**The assistant:** does nothing alone here.
**You decide:** the scope.
**Options:** "grill me thoroughly" (one question at a time), or state up front what is settled. Name a test viewer who watches later.

## p1 · Story
**You:** tell and decide the plot, world rules and motives.
**The assistant:** has the story checked for contradictions and by a blind test viewer.
**You decide:** for each gap whether to close it or leave it. After that your test viewer may see the story (screening 1).
**Options:** ask for variants, or ask the test viewer early for an idea round.

## p2 · Characters and places, rough
**You:** decide design and proportions.
**The assistant:** builds rough versions and checks dimensions, rig and whether every character fits into every place.
**You get:** a size comparison and a site plan to look at.
**Options:** variants side by side (a/b/c), a reference picture per character.

## p3 · Shot list and sound idea
**You:** decide shots, durations and the sound idea.
**The assistant:** fills in the list, calculates durations and focal lengths, has rules and clarity checked, and writes the **cue sheet**
(`./film cue-sheet`: every sound with film time, what is on screen and a box to tick, `docs/sound/CUE_SHEET.md`).
**You get:** the findings with a proposal for each, and the cue sheet as a checklist for the sound.
**Options:** "cut to N minutes", drop or add single shots.

## storyboard · Storyboard before building
**The assistant:** builds only placeholders and makes one rough picture per shot with "what happens" and "what you hear".
**You:** say "fine" or what is wrong, per ID (at most two fix rounds).
**You decide:** framing, arrangement, mood. Movement comes later.
**Look:** `cd ~/repos/<FILM> && ./film open renders/sheets/storyboard.png`

## p4 · Layout animatic (the film in rough form)
**The assistant:** places characters in key poses and sets paths and cameras until the checks are green.
**You:** watch the rough version without sound and sign off; your test viewer too (screening 2).
**Watch and comment:** `cd ~/repos/<FILM> && ./film start` (comments straight onto the picture).
**Options:** swapping a camera or a shot is still cheap now. The assistant builds the details only after your OK.

## p5 · Pilot scene
**The assistant:** builds one scene completely and measures how long rendering takes.
**You:** pick style and render engine from variants side by side and approve the final render of this scene.
**Options:** prettier and slower (Cycles) or fast (EEVEE); the assistant tells you the times.

## p6 · Detail, block by block
**The assistant:** builds details and movement per scene, checks numbers first and pictures second, and fixes things itself within fixed limits.
**You:** review in short pieces (one scene per round), then write "S01 done" in the chat.
**Watch and comment:** `cd ~/repos/<FILM> && ./film start`; in the window "Good" or "Reopen".
**Options:** "work everything in, I'm away": the assistant works through all comments and saves questions for you.

## p7 · Final render and picture lock
**The assistant:** renders all scenes in full quality and checks them. This takes long, also overnight.
**You:** start "Start film.command", keep the computer plugged in and watch the finished film (test viewer: screening 3).
**You decide:** picture lock, or a revision round.
**Check progress:** `cd ~/repos/<FILM> && ./film running`

## p8 · Sound, edit, titles
**The assistant:** lists all sound effects, places them frame-accurately and makes a rough mix.
**You:** choose key sounds and music, listen block by block and comment on time ranges.
**Listen:** `cd ~/repos/<FILM> && ./film start`; "Listen to sounds" at the top right, key T toggles the sound.
**Options:** titles and credits, music yes or no. From now on the picture only changes through a change request.
**After your approval:** the assistant shows what takes up space and can go, and asks. Without your yes nothing is deleted.

## revision · Revision after feedback
**You:** hand in feedback, also as a photo or voice note in `human_input/`.
**The assistant:** writes it down word for word, asks about unclear points, shows findings, affected shots and effort.
**You decide:** per finding change, keep, discard or later; then approve the whole list.
**Options:** as many rounds as you like until you set picture lock.

## short · Short path (one scene, at most 30 s)
**You approve:** briefing, characters (if any), storyboard, preview, final render. After that the assistant asks whether the single frames may be deleted.
**The assistant:** builds and checks alone in between. You do not need to program or operate Blender.
**Rendering:** the assistant renders itself and tells you beforehand; on request through the queue ("Start film.command").
**Watch and comment:** `cd ~/repos/<FILM> && ./film start`
**After the storyboard you choose:** step by step, or the assistant works alone up to the first preview (`/goal`, not yet tried on a real film).
**Options:** two variants per character, a different style (costs more), reference pictures, or switch to the full process if the film grows.

## always · At any time
Ask back, say "stop" or "explain that more simply". The assistant changes what has been decided only after your OK.
All commands: `cd ~/repos/<FILM> && ./film help`
