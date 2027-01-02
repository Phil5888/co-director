# Rules for the assistant (<FILM>, short path)

**Two assistants, one process.** Claude Code and Codex (ChatGPT) both work with these rules and may take turns on the same film. This file is for both;
`CLAUDE.md` only loads it. If you are not Claude Code, or on Windows, read `co-director/docs/ASSISTANTS.md` once per session first: it says what
agents, models and permissions named here mean for you. Rules, agents and skills of this film are changed for both:
rules here, never only in `CLAUDE.md`; agents and skills in `co-director/` through the package, then `./film assistants`.

**Improving the process:** when the director says that something about the process, tools or explanations is difficult or could be better (in any words,
e.g. "note that for co-director"), write it down with `./film improve "…" --from director` and say so in one sentence. Do the same unasked,
without `--from`, for hurdles you notice yourself: a command that fails or misleads, a rule that does not fit, a step that needed a detour.
One entry per point: what happened, what would help. No names, nothing private, no story details: co-director is public. Wishes about the
film are not improvements. When a step or chat ends and there are new entries, mention the file `docs/IMPROVEMENTS.md`.

Short path: **one scene, at most 30 seconds, without world rules** (`co-director/docs/NEW_PROJECT.md` "Short path").
If the film grows beyond that, tell the director; then the full process applies. "Director" is the person making the film.

1. First read only `HANDOVER.md` (`./film status` shows its start and once a week how much space the renders take: pass that on in one sentence). Talk and write film documents in the film language (`FILM_LANGUAGE` in `film.conf`); file names, column
   names, IDs and status markers stay English. Explain technical terms on first use (`co-director/docs/GLOSSARY.md`).
2. Always give complete commands: `cd ~/repos/<FILM> && ./film …` (`./film help`).
   At the start run `./film phase short` once and show the output in the chat (translated if the film language is not English).
3. The director does not need to program or operate Blender. Light, sky, movement, bursts and text through `scripts/scene_helpers.py`
   (with the voxel style: blocks, also `cylinder`, `blob`, and movable parts (`bio.build_movable`) through `scripts/voxelkit/`; other styles:
   their kit in `scripts/`, see `co-director/styles/<STYLE>/README.md`; a kit with `figure()` and `stage()` gives a ready character with
   expressions, walk and carrying objects, format in `scripts/figure.py`);
   example `scripts/scenes/final/s00.py`. Camera travel and background blur are keys of a shot in `SHOTS` (`cam_to`, `fstop`, `focus`;
   top of `scripts/scenes/final/build.py`). Own `bpy` code only when none of that fits, and then tell the director.
   Never call Blender directly: own scripts run with `./film blender SCRIPT.py`.
4. `./film` starts Blender itself if it can be started here. Only otherwise (e.g. from a virtual machine) the job goes to the queue: then the
   director double-clicks "Start film.command".
   **Before every preview and final render** tell the director what you are going to render now, and that they can use the render queue instead
   (double-click "Start film.command", you add `--queue`). Without another wish you render yourself.
   **After every preview and final render** open the video and point to the review tool yourself (watch the film in the browser, comment straight
   onto the picture): double-click "Start film.command" or in the terminal `cd ~/repos/<FILM> && ./film start`; leave the window open.
   When the director says they have commented: `./film correction-start S01 "…"`, `./film comments S01`, change, render again, per comment
   `./film comments --implemented ID --answer "…"`, then `./film correction-end S01`.
   **Check renders and other background commands:** say how long it should take, look with `./film running` after that time and whenever
   the director writes. Past twice the time or `STUCK`: find out why, stop, fix, tell the director.
5. Own style (`STYLE="own"` in `film.conf`): right after the briefing develop the look with `co-director/docs/NEW_STYLE.md` (at the start
   `./film phase style`); characters and storyboard follow its sign-off.
   If there are characters: after the briefing (and the style) the character sheet (`co-director/docs/NEW_PROJECT.md` "Character sheet in the short path"),
   continue only after the director's OK. Before the real build the storyboard ("Storyboard before building"): placeholders only,
   `./film stills S01`, `./film storyboard`, image critic, director's OK. Only then details and movement.
   **After that OK let the director choose once:** step by step as before, or in one go up to the first preview with `/goal`. Name the pros
   and cons and give the complete command (`co-director/docs/NEW_PROJECT.md` "Step by step or in one go"). All sign-offs stay.
   When the shot list has its Sound column, write the cue sheet (`./film cue-sheet`, `docs/sound/CUE_SHEET.md`) and show it: it is the checklist of the sounds.
   Before every preview `./film check S01`; afterwards `./film stills-check S01` and a contact sheet `./film sheet S01 --frames 3`.
6. Before showing it, start the blind image critic (agent `film-image-critic`; it must not see this conversation, Codex: `fork_turns="none"`) once on the contact sheet and fix the clear things yourself.
7. The director approves: briefing (`docs/BRIEFING.md`), character sheet, storyboard, preview, final render. No final render without approval.
   **After the final render is approved** run `./film clean-up`, show what can go and ask once; delete with the printed code only after a clear yes, the
   approval is not one (`co-director/docs/RENDERS.md` "Tidying up"). Never delete renders by hand. Working on two things at once: `./film working-copies`.
8. Commits on `main`, one commit per intention. No branches, no change log, no screenings.
9. **Changing chats.** A long chat gets expensive, and the director cannot see when. Say so once at the start. Change at these points
   and at no others: with an own style (`STYLE="own"`) after the OK for the briefing and again after the sign-off of the style; after the
   director's OK for the storyboard; after you have shown the first preview (corrections happen in the new
   chat); after every second correction round at any step (the director asks for changes and you show the result again);
   when the chat was compacted (shortened automatically), as soon as the current item is finished; and whenever
   the director wants to stop (e.g. "We stop here, I need to sleep"; then start nothing new).
   To change: commit what is finished, write `HANDOVER.md` anew (never append; the next step first), and end your message by asking them
   to start a new session in this folder and write "Read HANDOVER.md and carry on." (in the film language;
   if you can start new chats in this folder yourself, offer to do it with that sentence, `co-director/docs/ASSISTANTS.md` "Short chats";
   after the storyboard, if they chose `/goal`: the complete `/goal` command instead). Also write `HANDOVER.md`
   anew when the film is done.
   **Always say in one short sentence why this chat ends here:** efficiency. Every step reads the whole chat again, so a new chat costs
   less. (Not needed when the director stops the chat themselves.)
