# The co-director process

This folder describes **how** films are made, independent of the single film. Every film carries it as `co-director/`.
What applies to one film only (story, shot list, critique results, change log, roadmap) is **not** here but in the film's `docs/`.
New film: `./film new-project ~/repos/<FILM>` (template: `../template/`, tools: `../tools/`).

| File | Content | When |
|---|---|---|
| `ASSISTANTS.md` | Claude and ChatGPT (Codex) side by side: rules, agents, skills, models, permissions; Windows | once at the start if you are not Claude Code, and on Windows |
| `STEP_SIZES.md` | what the assistant does alone, what is presented, where the director decides beforehand; stop rules | at the start of every step |
| `NEW_STYLE.md` | a look of its own: reference pictures to choose from, comparison sheet, sign-off | film with `--style own`, or a new style pack |
| `OPTIONS.md` | per step: what the director can do and choose (`./film phase`) | when entering a step |
| `NEW_PROJECT.md` | creating a film, short path, phases P0–P8 with sign-offs | start of a film |
| `REVISION.md` | revising a finished or nearly finished film after critique | when there is critique |
| `CHANGES.md` | levels L0–L7, change request, impact analysis, way back to earlier phases | at every change to signed-off work |
| `CRITIQUE.md` | story and image critique: runs, inputs, comparison | at every critique run |
| `SOUND.md` | edit and sound (P8): cue sheet, timing lock, preview cut, sound list, checks, listening | from picture lock on |
| `REVIEW.md` | review in the browser: file tree, comments on the picture, jobs tab, flow | whenever the director reviews renders or sheets |
| `RENDERS.md` | layout of the `renders/` folder: which folder holds what, naming rules; tidying up, working copies | before creating a new folder under `renders/`; after the approval of the finished film |

General working rules (start and end of a session, who renders, commits): `WORKING_RULES.md`; render loop: `LOOP.md`; building and measuring
with the Blender MCP: `BLENDER_MCP.md`; shape of the handover: `HANDOVER_TEMPLATE.md`; installing: `INSTALLATION.md`; terms in plain
language: `GLOSSARY.md`.

## Terms (fixed, no synonyms)
- **Phase** (P0–P8): section of production with one result.
- **Sign-off:** end of a phase. The checks have passed and, where required, the director has agreed. Signed-off work is reopened only through a change request.
- **Level** (L0–L7): layer on which something is decided (story, scenes, shots, layout …). Used for the way back.
- **Change request, CR:** entry in the film's change log when signed-off work is to be changed.
- **Block:** group of scenes built together (same place or characters); the usual step size when building.
- **Scene** (S01) and **shot** (S01-02): a shot is an uncut camera take within a scene.
- **Finding** (F01), **deviation** (DV01), **counter-proposal**, **decision** (D001).
- **World rule** (W1), **motive/character goal** (M1), column **"Carries"**.
- **Screening** (1–3), **regular test viewer**, **picture lock**.
- **Contact sheet**, **preview**, **final render**, **queue**.
- **Level A/B/C** (alone / present / ask first), **report**, **handover** (`HANDOVER.md`).
- **Status markers:** `[open]`, `[proposed]`, `[fixed]`.
