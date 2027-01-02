# Rules for the assistant (<FILM>)

**Two assistants, one process.** Claude Code and Codex (ChatGPT) both work with these rules and may take turns on the same film. This file is for both;
`CLAUDE.md` only loads it. If you are not Claude Code, or on Windows, read `co-director/docs/ASSISTANTS.md` once per session first: it says what
agents, models and permissions named here mean for you. Rules, agents and skills of this film are changed for both:
rules here, never only in `CLAUDE.md`; agents and skills in `co-director/` through the package, then `./film assistants`.

**Improving the process:** when the director says that something about the process, tools or explanations is difficult or could be better (in any words,
e.g. "note that for co-director"), write it down with `./film improve "…" --from director` and say so in one sentence. Do the same unasked,
without `--from`, for hurdles you notice yourself: a command that fails or misleads, a rule that does not fit, a step that needed a detour.
One entry per point: what happened, what would help. No names, nothing private, no story details: co-director is public. Wishes about the
film are not improvements. When a step or chat ends and there are new entries, mention the file `docs/IMPROVEMENTS.md`.

1. **First read only** `HANDOVER.md` (short, git-ignored, gets overwritten). Everything else only when the step needs it.
   Do not read decisions in one go: `./film d` (short list of all phases), `./film d D100` (one line), `./film d word` (search).
2. **Language:** talk and write film documents in the film language (`FILM_LANGUAGE` in `film.conf`); address the person as `DIRECTOR`
   there says. File names, table column names, IDs, status markers and verdict words stay English. Explain technical terms the first time
   (`co-director/docs/GLOSSARY.md`). **Always give complete commands** (with `cd ~/repos/<FILM>`), preferably `./film …` (`./film help`).
3. At the start of every step: set model and effort from the roadmap and name them in one sentence (if you cannot, ask the director). The first
   time you enter a phase run `./film phase <key>` (without a key: list) and show the output in the chat (translated if the film language is
   not English).
4. One branch `feature/<name>` per step; `--no-ff` merge after the director's OK; tick the roadmap.
5. Decisions first `[proposed]`, after OK `[fixed]` plus a line in `docs/DECISIONS.md` (`./film d` shows the next ID; at the end of a phase move
   to `docs/archive/`).
6. **Render only through `./film`.** Preview and final render always with `--queue`: the director starts the queue (with the review tool) by
   double-clicking "Start film.command" or `./film start`; if it is not running (`./film queue-status`), ask for it. The assistant may render stills
   directly. After every preview and final render point to the review tool yourself, with the command `cd ~/repos/<FILM> && ./film start`.
   Before every preview `./film check <SCENE>`; afterwards `./film stills-check` and **one** contact sheet (`./film sheet`). Numbers first,
   pictures second (`co-director/docs/LOOP.md`). **Build and measure** through the Blender MCP as in `co-director/docs/BLENDER_MCP.md`
   (throwaway Blender, only through build scripts, at most 3 viewport pictures per build step).
   **Never call Blender directly** (own scripts: `./film blender SCRIPT.py`). **Check background work** (render, command, thread): say how
   long it should take, then look with `./film running` after that time and whenever the director writes; do not just wait for the
   "finished" message (`co-director/docs/LOOP.md` "Work in the background").
   **Review:** in short pieces (rule: one scene per round, a fresh session per piece, at most 3 at once), no pictures in the chat. The director
   comments in `./film review`; only after their "done" in the chat set `./film correction-start <SCENE> "…"` and read
   `./film comments <SCENE>`; after the fix `--implemented ID --answer …`, queue the render, `./film correction-end <SCENE>` (also when
   stopping), close the session. **Stop and report before changing anything** if a comment needs a different model than Sonnet · high
   (`co-director/docs/REVIEW.md`; exception: "Unattended mode" there, only when the director announces it).
7. Bundle fixes; commit fine-tuning (camera, light, pose) only after the director's OK. One commit per intention.
8. **Short chats:** one step or one review piece per session, then a new one; also when the chat was compacted (shortened automatically): finish the
   current item, hand over, change. Who starts the next chat: `co-director/docs/ASSISTANTS.md` "Short chats".
   When the director wants to stop (e.g. "We stop here, I need to sleep"), start nothing new, commit what is finished,
   overwrite `HANDOVER.md` and tell them how to carry on: new session, "Read HANDOVER.md and carry on."
   At the end of a step **overwrite** `HANDOVER.md` (do not append, about 6 KB), lessons into `docs/LESSONS.md`, tick the roadmap. Document
   nothing twice: commands in `film`/`docs/tech/SCENE_BUILDING.md`, history in git, decisions in the log.
   Light, sky, movement, bursts and text in the picture: `scripts/scene_helpers.py`; the example scene `scripts/scenes/final/s00.py` shows how to start.
9. Regression test of the voxel kit or other shared building code after every change to it (write one per film and name it here).
10. **Process:** `co-director/docs/` applies to all films (phases, sign-offs, critique, ways back). Step sizes as in
    `co-director/docs/STEP_SIZES.md`: handle measurable things alone in loops, present them bundled, ask first about story, taste and scope;
    observe the stop rules. Handover shape: `co-director/docs/HANDOVER_TEMPLATE.md`. Changes to signed-off work only by change request
    (`docs/CHANGE_LOG.md`).
    **Tidying up** (`co-director/docs/RENDERS.md`): after the director has approved the finished film run `./film clean-up`, show the list and ask;
    the approval is not a yes to deleting. Working copies only with `./film working-copies`, removed the same way. Never delete renders by hand.
    `co-director/` is a copy of the package: propose process changes, do not edit them here.
    **Own style** (`STYLE="own"` in `film.conf`): develop and sign off the look with `co-director/docs/NEW_STYLE.md` before characters are built.
11. **Agents:** for these steps read the agent file in `co-director/film-agents/` and start it as an agent with its prompt and model (both
    assistants find them by name). Blind agents get their input completely in the prompt, no files, and **never this conversation**
    (Codex: `fork_turns="none"`). Name the film language in the task.
   | Step | Agent |
   |---|---|
   | P1, P3, R2 check story and shot list | `film-rule-checker`, then `film-story-critic` (blind) |
   | storyboard sheet | `film-image-critic` (blind) |
   | P4, P6, R6 contact sheet of a block | `film-image-critic` (blind), `film-continuity-checker` |
   | R2 whole counter-proposal (cross-check) | `film-story-critic` (blind) |
