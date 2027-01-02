# Changes and the way back to earlier phases

Principle: **fix a mistake on the level where it was made, then let it flow downwards.**
Covering a story mistake with a camera or a pose creates a second mistake.
A film's change log lives in its own repo: `docs/CHANGE_LOG.md` (not in this folder).

## Levels
Every level has a source and checks that must pass before it is signed off.

| Level | Content | Source (in the film repo) | Checks |
|---|---|---|---|
| **L0 World and story** | logline, world rules (`W1…`), motives and character goals (`M1…`), characters, plot | `story/STORY.md`, story decisions | rule checker, critique 1 |
| **L1 Scenes** | scene list: who, where, what, mood | `story/SCENES.md` | critique 1 |
| **L2 Shots** | shot list with content, sound, duration, column "Carries" (W/M) | `story/SHOTS.md` | critique 2, rule checker |
| **L3 Layout** | cameras, paths, key poses, rough places, temp sound | scene modules, layout animatic | critique 3, layout sign-off |
| **L4 Characters and places** | detail, facial expressions, props | character and place modules, character sheets | regression tests, visual check |
| **L5 Animation** | movement per scene | scene modules | `./film check`, stills, preview, image critique |
| **L6 Light and render** | light, engine, final render | light module, renders | `stills-check`, sign-off |
| **L7 Sound and edit** | sound effects, music, mix | sound list, cut | sign-off |

## Root level
**The level where the mistake was made**, not the one where it shows up. Test **from bottom to top**: start at the level where it shows.
Can the finding be fixed here **without breaking or covering up a commitment of a higher level**?
Yes → that is the root level. No → go one level up and ask again. Example: a different head turn (L5) only hides a contradiction between
two story commitments → L0. This way small picture mistakes stay small.
A **new version** (taking a whole counter-proposal) is a change request with root level L0 and impact "everything from L0", going back
as described in `NEW_PROJECT.md`.

## World rules, motives and "Carries"
- World rules `W1 …` and motives/character goals `M1 …` are numbered in `story/STORY.md`. Numbers are never reused;
  a dropped one stays with "dropped (Dxxx)".
- The shot list has the column **"Carries"**: which W/M the shot shows or needs (may be empty). The assistant fills it once after the story
  sign-off (level A), the director spot-checks (B); after that it is maintained with every L2 change.
- **Check rule:** every W and every M needs at least one shot that **introduces** it before it carries the plot.
  The rule checker reports shots that break a W without listing that as intent in "Carries".

## When a change request is needed
| Case | Form |
|---|---|
| **L0–L2** touched, a commitment (decision ID, W, M) changes, or more than one block affected | **full change request** (table below, options, grilling) |
| correction of signed-off shots on **L3–L6 within one block**, without a changed commitment (light, camera, pose) | **small change request**: one line in the log (ID, shots, level, what, why, state); bundled sign-off like other fixes. If it grows beyond that, it becomes a full one |
| **not yet signed off** (current block, previews) | no change request, normal fix rounds |

## Change request (CR)
**Findings and deviations** (`docs/feedback/FINDINGS.md`) are the stock; **a change request is an intention to change something signed off**.
It is opened as soon as a change is seriously considered (in R3/R4 of a revision, or from your own observation) and can **bundle**
several findings and deviations with the same cause. `FINDINGS.md` points to the CR number under "Decision". Fields of a full CR:

| Field | Content |
|---|---|
| ID | `CR001`, numbered per film |
| Trigger | source (critic run, human feedback with file, own observation) and shot ID |
| Findings | F/DV numbers (if any) and the common cause in one sentence |
| Root level | by the test above |
| Touches | W/M, decision IDs, characters, places, props |
| Options | 2–3 solutions with consequences; decided by grilling (level C) |
| Decision | chosen option, new or changed decision ID |
| Impact | affected scenes, shots and files per level |
| State | open · decided · flowed through to Lx · done |

**Opening and closing**
- **open** opens nothing: only investigate and describe options. Probes for the decision (test still, pose probe) only under
  `renders/probe/` or on their own branch, never merged into signed-off modules.
- **decided** opens exactly what is listed under "Impact" (shots and files per level); everything else stays signed off.
  If building finds more: a new CR, or an extension with the director's OK.
- **flowed through to Lx**: each level is closed again as soon as its checks pass for the opened shots.
  **done**: all levels down to the lowest affected one are signed off again.

## Impact analysis (level A, the result is presented)
1. **Find references:** world rule → shots with this rule in "Carries"; character → scene list and scene modules; decision →
   `grep -rn "D0xx" docs scripts`.
2. **Rate every shot found:** `change` · `check` (visual check) · `untouched`.
3. **Cost:** new or dropped shots, duration, new assets, affected blocks, rough number of render runs (information, not a limit).
4. **Plan the flow:** per level, from the root level down, the affected shots and their checks. Untouched shots stay signed off.

## Flow
- Always **top down**: decide all L0 changes first, then L1, L2 … A story change can make camera fixes unnecessary.
- Every level is signed off again, but only for the affected shots. Critique 2 still runs over the whole shot list, because connections shift.
- Signed-off work is opened only when a change request names it. No "while we're at it".
- Finished change requests stay in the log; the decision is in `DECISIONS.md` (the old line stays, the new one points to it).
