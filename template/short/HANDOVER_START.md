# Handover: <FILM>

_As of <DATE>, newly created in the short path (one scene, at most 30 s). Git: `main`, first commit._

## First (next step: briefing)
1. `cd ~/repos/<FILM> && ./film doctor`; trial run: `./film stills S00`.
2. **Briefing:** let the director tell freely, fill in `docs/BRIEFING.md`, ask only what is missing (one question at a time), give your
   assessment, get the OK. Style and references: `references/README.md`. Film language: `FILM_LANGUAGE` in `film.conf`.
3. **Own style only** (`STYLE="own"`): `co-director/docs/NEW_STYLE.md` before anything else is built.
   **Characters**, if there are any: `scripts/scenes/final/characters.py` → `./film stills CHARACTERS` →
   `./film variants renders/final_preview/stills/FIG-*.png` → director's OK (`co-director/docs/NEW_PROJECT.md` "Character sheet in the short path").
4. Shots as a table in `docs/story/SHOTS.md`, director's sign-off.
5. **Storyboard:** `scripts/scenes/final/s01.py` with placeholders only → `./film stills S01` → `./film storyboard` → image critic → director's OK.
   Then the director chooses: step by step, or in one go up to the first preview with `/goal` (CLAUDE.md rule 5).
6. Build out `s01.py` → `./film check S01` → `./film stills S01` → `./film preview S01` → `./film sheet S01 --frames 3`.
   Then open the video for the director **and name the review tool** (`cd ~/repos/<FILM> && ./film start`; CLAUDE.md rule 4).
7. After approval: `./film final S01`, then `./film assemble S01`.

## State
- Nothing built yet. Style: still open.

## Open points
- Backup (private remote, `BACKUP_DIR` in `film.conf`) before the final render.
